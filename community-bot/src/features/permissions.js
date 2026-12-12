'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, PermissionsBitField, InteractionContextType } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral } = require('../lib/utils');

/*
 * Uprawnienia do komend ustawiane przez /permisje.
 * Dla każdej komendy: allow = role, które mogą jej używać, deny = role zablokowane.
 *  1. Administrator serwera – zawsze może wszystko.
 *  2. Rola z listy „zablokowane” – nie może.
 *  3. Lista „dozwolone” niepusta – może tylko ktoś z jedną z tych ról (nawet bez uprawnień Discorda).
 *  4. W przeciwnym razie obowiązuje domyślne uprawnienie komendy (np. Banowanie dla /ban).
 */

const SELF = 'permisje';

const PERM_NAMES = {
  Administrator: 'Administrator', ManageGuild: 'Zarządzanie serwerem', ManageMessages: 'Zarządzanie wiadomościami',
  ManageChannels: 'Zarządzanie kanałami', ManageRoles: 'Zarządzanie rolami', BanMembers: 'Banowanie członków',
  KickMembers: 'Wyrzucanie członków', ModerateMembers: 'Wyciszanie członków',
};

function describePerm(bits) {
  if (!bits) return 'każdy';
  return new PermissionsBitField(bits).toArray().map((p) => PERM_NAMES[p] ?? p).join(', ');
}

/**
 * Sprawdza, czy członek może użyć komendy. Zwraca { allowed, granted, reason }.
 * granted = true, gdy dostęp dała rola z /permisje (pomija wewnętrzne sprawdzanie uprawnień).
 */
function check(interaction, cmd) {
  const member = interaction.member;
  if (member.permissions.has(PermissionFlagsBits.Administrator)) return { allowed: true, granted: true };
  if (cmd.data.name === SELF) return { allowed: false, reason: 'Tylko administrator może zarządzać uprawnieniami.' };

  const rule = db.guild(interaction.guildId).permissions[cmd.data.name];
  const has = (ids) => ids?.some((id) => member.roles.cache.has(id));
  if (has(rule?.deny)) return { allowed: false, reason: 'Twoja rola ma zablokowany dostęp do tej komendy.' };
  if (rule?.allow?.length) {
    return has(rule.allow)
      ? { allowed: true, granted: true }
      : { allowed: false, reason: `Tej komendy mogą używać tylko role: ${rule.allow.map((r) => `<@&${r}>`).join(', ')}.` };
  }
  if (cmd.requiredPerm && !member.permissions.has(cmd.requiredPerm)) {
    return { allowed: false, reason: `Potrzebujesz uprawnienia: **${describePerm(cmd.requiredPerm)}**.` };
  }
  return { allowed: true, granted: false };
}

const commandOpt = (o) => o.setName('komenda').setDescription('Nazwa komendy, np. ban').setRequired(true).setAutocomplete(true);
const roleOpt = (o) => o.setName('rola').setDescription('Rola').setRequired(true);

const command = new SlashCommandBuilder()
  .setName(SELF)
  .setDescription('Uprawnienia do komend bota')
  .setDefaultMemberPermissions(PermissionFlagsBits.Administrator)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('zezwol').setDescription('Pozwól roli używać komendy (wtedy TYLKO dozwolone role + admini)')
    .addStringOption(commandOpt).addRoleOption(roleOpt))
  .addSubcommand((s) => s.setName('zablokuj').setDescription('Zablokuj roli dostęp do komendy')
    .addStringOption(commandOpt).addRoleOption(roleOpt))
  .addSubcommand((s) => s.setName('usun').setDescription('Usuń rolę z reguł komendy')
    .addStringOption(commandOpt).addRoleOption(roleOpt))
  .addSubcommand((s) => s.setName('reset').setDescription('Przywróć domyślne uprawnienia komendy')
    .addStringOption(commandOpt))
  .addSubcommand((s) => s.setName('lista').setDescription('Pokaż uprawnienia komend')
    .addStringOption((o) => o.setName('komenda').setDescription('Tylko ta komenda').setAutocomplete(true)));

async function execute(interaction) {
  const perms = db.guild(interaction.guildId).permissions;
  const commands = interaction.client.botCommands;
  const sub = interaction.options.getSubcommand();
  const name = interaction.options.getString('komenda')?.replace(/^\//, '').toLowerCase().trim();
  const cmd = name ? commands.get(name) : null;
  if (name && !cmd) return fail(interaction, `Nie ma komendy \`/${name}\`.`);
  if (cmd?.data.name === SELF && sub !== 'lista') return fail(interaction, '`/permisje` jest zawsze tylko dla administratorów.');

  if (sub === 'lista') {
    const show = cmd ? [cmd] : [...commands.values()].filter((c) => c.data.name !== SELF);
    const lines = show.map((c) => {
      const r = perms[c.data.name];
      const parts = [];
      if (r?.allow?.length) parts.push(`✅ ${r.allow.map((id) => `<@&${id}>`).join(' ')}`);
      else parts.push(`domyślnie: ${describePerm(c.requiredPerm)}`);
      if (r?.deny?.length) parts.push(`⛔ ${r.deny.map((id) => `<@&${id}>`).join(' ')}`);
      return `\`/${c.data.name}\` – ${parts.join(' · ')}`;
    });
    const e = embed(COLORS.info).setTitle('🔐 Uprawnienia do komend')
      .setDescription(lines.join('\n').slice(0, 4000))
      .setFooter({ text: 'Administratorzy mają zawsze dostęp do wszystkiego.' });
    return ephemeral(interaction, { embeds: [e] });
  }

  if (sub === 'reset') {
    delete perms[name];
    db.save();
    return ok(interaction, `Przywrócono domyślne uprawnienia \`/${name}\` (${describePerm(cmd.requiredPerm)}).`);
  }

  const role = interaction.options.getRole('rola');
  const rule = (perms[name] ??= { allow: [], deny: [] });
  const without = (list) => list.filter((id) => id !== role.id);
  rule.allow = without(rule.allow);
  rule.deny = without(rule.deny);
  if (sub === 'zezwol') rule.allow.push(role.id);
  if (sub === 'zablokuj') rule.deny.push(role.id);
  if (!rule.allow.length && !rule.deny.length) delete perms[name];
  db.save();

  if (sub === 'zezwol') {
    return ok(interaction, `${role} może używać \`/${name}\`.\nOd teraz tę komendę mogą używać **tylko** dozwolone role (oraz administratorzy).`);
  }
  if (sub === 'zablokuj') return ok(interaction, `${role} nie może używać \`/${name}\`.`);
  return ok(interaction, `Usunięto ${role} z reguł \`/${name}\`.`);
}

async function autocomplete(interaction) {
  const q = interaction.options.getFocused().replace(/^\//, '').toLowerCase();
  const names = [...interaction.client.botCommands.keys()].filter((n) => n !== SELF && n.includes(q)).sort();
  await interaction.respond(names.slice(0, 25).map((n) => ({ name: `/${n}`, value: n })));
}

module.exports = { name: 'Uprawnienia', commands: [{ data: command, execute, autocomplete }], check };
