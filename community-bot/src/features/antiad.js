'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, ephemeral } = require('../lib/utils');
const { isExempt, punish } = require('../lib/automod');

const INVITE_RE = /(?:https?:\/\/)?(?:www\.)?(?:discord(?:app)?\.com\/invite|discord\.gg|dsc\.gg|discord\.me|invite\.gg)\/([\w-]{2,})/gi;

/** Zwraca true, jeśli wiadomość zawiera zaproszenie na inny serwer. */
async function hasForeignInvite(message) {
  for (const m of message.content.matchAll(INVITE_RE)) {
    const invite = await message.client.fetchInvite(m[1]).catch(() => null);
    // Zaproszenia na własny serwer są dozwolone; nieznane / wygasłe traktujemy jako reklamę.
    if (!invite || invite.guild?.id !== message.guild.id) return true;
  }
  return false;
}

const command = new SlashCommandBuilder()
  .setName('antyreklama')
  .setDescription('Blokowanie zaproszeń na inne serwery Discord')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('wlacz').setDescription('Włącz Anty Reklamę'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz Anty Reklamę'))
  .addSubcommand((s) => s.setName('zwolnij-role').setDescription('Przełącz zwolnienie roli z filtra')
    .addRoleOption((o) => o.setName('rola').setDescription('Rola').setRequired(true)))
  .addSubcommand((s) => s.setName('status').setDescription('Pokaż ustawienia'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).antiAd;
  const sub = interaction.options.getSubcommand();
  if (sub === 'wlacz' || sub === 'wylacz') {
    cfg.enabled = sub === 'wlacz';
    db.save();
    return ok(interaction, `Anty Reklama ${cfg.enabled ? 'włączona' : 'wyłączona'}.`);
  }
  if (sub === 'zwolnij-role') {
    const role = interaction.options.getRole('rola');
    const idx = cfg.exemptRoles.indexOf(role.id);
    if (idx === -1) cfg.exemptRoles.push(role.id); else cfg.exemptRoles.splice(idx, 1);
    db.save();
    return ok(interaction, `Rola ${role} ${idx === -1 ? 'jest teraz zwolniona z' : 'nie jest już zwolniona z'} Anty Reklamy.`);
  }
  return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('📢 Anty Reklama').addFields(
    { name: 'Status', value: cfg.enabled ? '🟢 włączona' : '🔴 wyłączona', inline: true },
    { name: 'Zwolnione role', value: cfg.exemptRoles.map((r) => `<@&${r}>`).join(', ') || 'brak', inline: true },
  ).setFooter({ text: 'Zaproszenia na ten serwer są dozwolone.' })] });
}

async function check(message) {
  if (!message.guild || message.author?.bot || !message.content) return;
  const cfg = db.guild(message.guild.id).antiAd;
  if (!cfg.enabled || isExempt(message.member, cfg.exemptRoles)) return;
  if (await hasForeignInvite(message)) await punish(message, '📢 Anty Reklama', 'Reklamowanie innych serwerów jest zabronione.');
}

const events = {
  [Events.MessageCreate]: check,
  // Łapie też reklamy dopisane przez edycję wiadomości.
  async [Events.MessageUpdate](oldMsg, newMsg) {
    if (newMsg.partial) newMsg = await newMsg.fetch().catch(() => null);
    if (newMsg && oldMsg.content !== newMsg.content) await check(newMsg);
  },
};

module.exports = { name: 'Anty Reklama', commands: [{ data: command, execute }], events };
