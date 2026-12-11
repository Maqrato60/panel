'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, ok, fail, fill } = require('../lib/utils');

const DEFAULT_MSG = 'Witaj {user} na **{server}**! 🎉\nJesteś naszym **{memberCount}.** członkiem. Zapoznaj się z regulaminem i baw się dobrze!';
const PLACEHOLDERS = '`{user}` – wzmianka, `{user.name}` – nazwa, `{user.tag}`, `{server}` – nazwa serwera, `{memberCount}` – liczba członków';

function build(member, cfg) {
  return {
    content: `${member}`,
    embeds: [embed()
      .setAuthor({ name: member.guild.name, iconURL: member.guild.iconURL() ?? undefined })
      .setTitle('👋 Nowy członek!')
      .setDescription(fill(cfg.message || DEFAULT_MSG, member))
      .setThumbnail(member.user.displayAvatarURL({ size: 256 }))],
  };
}

async function send(member) {
  const cfg = db.guild(member.guild.id).welcome;
  if (!cfg.enabled || !cfg.channelId) return;
  const channel = await member.guild.channels.fetch(cfg.channelId).catch(() => null);
  if (channel?.isTextBased()) await channel.send(build(member, cfg));
}

const command = new SlashCommandBuilder()
  .setName('powitania')
  .setDescription('Wiadomości powitalne i autorola')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Włącz powitania na kanale')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał powitań').addChannelTypes(ChannelType.GuildText).setRequired(true))
    .addStringOption((o) => o.setName('wiadomosc').setDescription('Treść ({user}, {server}, {memberCount}…). \\n = nowa linia').setMaxLength(2000)))
  .addSubcommand((s) => s.setName('autorola').setDescription('Rola nadawana każdemu nowemu członkowi')
    .addRoleOption((o) => o.setName('rola').setDescription('Rola (puste = wyłącz autorolę)')))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz powitania'))
  .addSubcommand((s) => s.setName('test').setDescription('Wyślij testowe powitanie'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).welcome;
  const sub = interaction.options.getSubcommand();
  if (sub === 'ustaw') {
    cfg.enabled = true;
    cfg.channelId = interaction.options.getChannel('kanal').id;
    const msg = interaction.options.getString('wiadomosc');
    if (msg) cfg.message = msg.replace(/\\n/g, '\n');
    db.save();
    return ok(interaction, `Powitania włączone na <#${cfg.channelId}>.\nDostępne zmienne: ${PLACEHOLDERS}`);
  }
  if (sub === 'autorola') {
    const role = interaction.options.getRole('rola');
    if (role && (role.managed || role.position >= interaction.guild.members.me.roles.highest.position)) {
      return fail(interaction, 'Nie mogę nadawać tej roli – przenieś rolę bota wyżej.');
    }
    cfg.autoRoleId = role?.id ?? null;
    db.save();
    return ok(interaction, role ? `Nowi członkowie dostaną rolę ${role}.` : 'Autorola wyłączona.');
  }
  if (sub === 'wylacz') { cfg.enabled = false; db.save(); return ok(interaction, 'Powitania wyłączone.'); }
  if (!cfg.channelId) return fail(interaction, 'Najpierw ustaw kanał: `/powitania ustaw`.');
  await interaction.channel.send(build(interaction.member, cfg));
  return ok(interaction, 'Wysłano podgląd powitania.');
}

const events = {
  async [Events.GuildMemberAdd](member) {
    const cfg = db.guild(member.guild.id).welcome;
    if (cfg.autoRoleId && !member.user.bot) await member.roles.add(cfg.autoRoleId, 'Autorola').catch(() => null);
    await send(member);
  },
};

module.exports = { name: 'Powitania', commands: [{ data: command, execute }], events };
