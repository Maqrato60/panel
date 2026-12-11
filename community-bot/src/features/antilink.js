'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral } = require('../lib/utils');
const { isExempt, punish } = require('../lib/automod');

const URL_RE = /\b(?:https?:\/\/|www\.)([^\s/<>]+)[^\s<>]*/gi;

function findBlockedLink(content, whitelist) {
  for (const m of content.matchAll(URL_RE)) {
    const host = m[1].toLowerCase().replace(/^www\./, '').replace(/:\d+$/, '');
    const allowed = whitelist.some((d) => host === d || host.endsWith(`.${d}`));
    if (!allowed) return host;
  }
  return null;
}

const command = new SlashCommandBuilder()
  .setName('antylink')
  .setDescription('Blokowanie linków')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('wlacz').setDescription('Włącz blokowanie linków'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz blokowanie linków'))
  .addSubcommand((s) => s.setName('dozwolone-dodaj').setDescription('Dodaj dozwoloną domenę')
    .addStringOption((o) => o.setName('domena').setDescription('Np. youtube.com').setRequired(true)))
  .addSubcommand((s) => s.setName('dozwolone-usun').setDescription('Usuń dozwoloną domenę')
    .addStringOption((o) => o.setName('domena').setDescription('Domena').setRequired(true)))
  .addSubcommand((s) => s.setName('zwolnij-role').setDescription('Przełącz zwolnienie roli z filtra')
    .addRoleOption((o) => o.setName('rola').setDescription('Rola').setRequired(true)))
  .addSubcommand((s) => s.setName('status').setDescription('Pokaż ustawienia'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).antiLink;
  const sub = interaction.options.getSubcommand();
  if (sub === 'wlacz' || sub === 'wylacz') {
    cfg.enabled = sub === 'wlacz';
    db.save();
    return ok(interaction, `Anty Link ${cfg.enabled ? 'włączony' : 'wyłączony'}.`);
  }
  if (sub === 'dozwolone-dodaj' || sub === 'dozwolone-usun') {
    const domain = interaction.options.getString('domena').toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').split('/')[0];
    if (!/^[a-z0-9.-]+\.[a-z]{2,}$/.test(domain)) return fail(interaction, 'To nie wygląda na poprawną domenę.');
    if (sub === 'dozwolone-dodaj') { if (!cfg.whitelist.includes(domain)) cfg.whitelist.push(domain); }
    else cfg.whitelist = cfg.whitelist.filter((d) => d !== domain);
    db.save();
    return ok(interaction, `${sub === 'dozwolone-dodaj' ? 'Dodano' : 'Usunięto'} domenę \`${domain}\`.`);
  }
  if (sub === 'zwolnij-role') {
    const role = interaction.options.getRole('rola');
    const idx = cfg.exemptRoles.indexOf(role.id);
    if (idx === -1) cfg.exemptRoles.push(role.id); else cfg.exemptRoles.splice(idx, 1);
    db.save();
    return ok(interaction, `Rola ${role} ${idx === -1 ? 'jest teraz zwolniona z' : 'nie jest już zwolniona z'} filtra linków.`);
  }
  return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('🔗 Anty Link').addFields(
    { name: 'Status', value: cfg.enabled ? '🟢 włączony' : '🔴 wyłączony', inline: true },
    { name: 'Zwolnione role', value: cfg.exemptRoles.map((r) => `<@&${r}>`).join(', ') || 'brak', inline: true },
    { name: 'Dozwolone domeny', value: cfg.whitelist.map((d) => `\`${d}\``).join(', ') || 'brak' },
  ).setFooter({ text: 'Osoby z uprawnieniem „Zarządzanie wiadomościami” są zawsze pomijane.' })] });
}

const events = {
  async [Events.MessageCreate](message) {
    if (!message.guild || message.author.bot || !message.content) return;
    const cfg = db.guild(message.guild.id).antiLink;
    if (!cfg.enabled || isExempt(message.member, cfg.exemptRoles)) return;
    const host = findBlockedLink(message.content, cfg.whitelist);
    if (host) await punish(message, '🔗 Anty Link', `Wysyłanie linków jest tu zabronione (\`${host}\`).`);
  },
};

module.exports = { name: 'Anty Link', commands: [{ data: command, execute }], events };
