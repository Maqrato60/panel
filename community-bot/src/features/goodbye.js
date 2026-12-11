'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, fill } = require('../lib/utils');

const DEFAULT_MSG = '**{user.name}** opuścił serwer. 😢 Zostało nas **{memberCount}**.';

const build = (member, cfg) => ({
  embeds: [embed(COLORS.muted)
    .setTitle('👋 Do zobaczenia!')
    .setDescription(fill(cfg.message || DEFAULT_MSG, member))
    .setThumbnail(member.user.displayAvatarURL({ size: 256 }))],
});

const command = new SlashCommandBuilder()
  .setName('pozegnania')
  .setDescription('Wiadomości pożegnalne')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Włącz pożegnania na kanale')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał pożegnań').addChannelTypes(ChannelType.GuildText).setRequired(true))
    .addStringOption((o) => o.setName('wiadomosc').setDescription('Treść ({user.name}, {server}, {memberCount}…)').setMaxLength(2000)))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz pożegnania'))
  .addSubcommand((s) => s.setName('test').setDescription('Wyślij testowe pożegnanie'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).goodbye;
  const sub = interaction.options.getSubcommand();
  if (sub === 'ustaw') {
    cfg.enabled = true;
    cfg.channelId = interaction.options.getChannel('kanal').id;
    const msg = interaction.options.getString('wiadomosc');
    if (msg) cfg.message = msg.replace(/\\n/g, '\n');
    db.save();
    return ok(interaction, `Pożegnania włączone na <#${cfg.channelId}>.`);
  }
  if (sub === 'wylacz') { cfg.enabled = false; db.save(); return ok(interaction, 'Pożegnania wyłączone.'); }
  if (!cfg.channelId) return fail(interaction, 'Najpierw ustaw kanał: `/pozegnania ustaw`.');
  await interaction.channel.send(build(interaction.member, cfg));
  return ok(interaction, 'Wysłano podgląd pożegnania.');
}

const events = {
  async [Events.GuildMemberRemove](member) {
    const cfg = db.guild(member.guild.id).goodbye;
    if (!cfg.enabled || !cfg.channelId) return;
    const channel = await member.guild.channels.fetch(cfg.channelId).catch(() => null);
    if (channel?.isTextBased()) await channel.send(build(member, cfg));
  },
};

module.exports = { name: 'Pożegnania', commands: [{ data: command, execute }], events };
