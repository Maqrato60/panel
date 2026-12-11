'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, ok, fail, fill } = require('../lib/utils');

const BOOST_COLOR = 0xF47FFF;
const DEFAULT_MSG = 'Ogromne dzięki {user} za boost serwera **{server}**! 💜';

function build(member, cfg) {
  const g = member.guild;
  return {
    content: `${member}`,
    embeds: [embed(BOOST_COLOR)
      .setTitle('🚀 Nowy boost!')
      .setDescription(fill(cfg.message || DEFAULT_MSG, member))
      .setThumbnail(member.user.displayAvatarURL({ size: 256 }))
      .addFields(
        { name: 'Boosty serwera', value: String(g.premiumSubscriptionCount ?? 0), inline: true },
        { name: 'Poziom', value: String(g.premiumTier), inline: true },
      )],
  };
}

const command = new SlashCommandBuilder()
  .setName('boosty')
  .setDescription('Podziękowania za boosty serwera')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Ustaw kanał podziękowań')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText).setRequired(true))
    .addStringOption((o) => o.setName('wiadomosc').setDescription('Treść ({user}, {server}…)').setMaxLength(2000)))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz podziękowania'))
  .addSubcommand((s) => s.setName('test').setDescription('Wyślij testowe podziękowanie'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).boosts;
  const sub = interaction.options.getSubcommand();
  if (sub === 'ustaw') {
    cfg.enabled = true;
    cfg.channelId = interaction.options.getChannel('kanal').id;
    const msg = interaction.options.getString('wiadomosc');
    if (msg) cfg.message = msg.replace(/\\n/g, '\n');
    db.save();
    return ok(interaction, `Podziękowania za boosty będą na <#${cfg.channelId}>.`);
  }
  if (sub === 'wylacz') { cfg.enabled = false; db.save(); return ok(interaction, 'Podziękowania za boosty wyłączone.'); }
  if (!cfg.channelId) return fail(interaction, 'Najpierw ustaw kanał: `/boosty ustaw`.');
  await interaction.channel.send(build(interaction.member, cfg));
  return ok(interaction, 'Wysłano podgląd.');
}

const events = {
  async [Events.GuildMemberUpdate](oldM, newM) {
    if (oldM.partial || oldM.premiumSinceTimestamp || !newM.premiumSinceTimestamp) return;
    const cfg = db.guild(newM.guild.id).boosts;
    if (!cfg.enabled || !cfg.channelId) return;
    const channel = await newM.guild.channels.fetch(cfg.channelId).catch(() => null);
    if (channel?.isTextBased()) await channel.send(build(newM, cfg));
  },
};

module.exports = { name: 'Boosty', commands: [{ data: command, execute }], events };
