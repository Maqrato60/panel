'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType } = require('discord.js');
const db = require('../lib/db');
const { embed, ok, fail, requirePerm, ts } = require('../lib/utils');

// Discord pozwala zmienić nazwę kanału 2 razy na 10 minut – odświeżamy co 10 minut.
const INTERVAL = 10 * 60e3;

const COUNTERS = {
  members: { label: '👥 Członkowie', get: (g) => g.memberCount },
  humans: { label: '👤 Ludzie', get: (g) => g.members.cache.filter((m) => !m.user.bot).size },
  bots: { label: '🤖 Boty', get: (g) => g.members.cache.filter((m) => m.user.bot).size },
  boosts: { label: '🚀 Boosty', get: (g) => g.premiumSubscriptionCount ?? 0 },
};

async function update(guild) {
  const cfg = db.guild(guild.id).stats;
  for (const [key, id] of Object.entries(cfg.channels)) {
    const channel = guild.channels.cache.get(id);
    if (!channel || !COUNTERS[key]) continue;
    const name = `${COUNTERS[key].label}: ${COUNTERS[key].get(guild)}`;
    if (channel.name !== name) await channel.setName(name).catch(() => null);
  }
}

const command = new SlashCommandBuilder()
  .setName('statystyki')
  .setDescription('Statystyki serwera')
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('serwer').setDescription('Pokaż statystyki serwera'))
  .addSubcommand((s) => s.setName('kanaly').setDescription('[Admin] Utwórz kanały-liczniki statystyk'))
  .addSubcommand((s) => s.setName('usun').setDescription('[Admin] Usuń kanały-liczniki'));

async function execute(interaction) {
  const { guild } = interaction;
  const cfg = db.guild(guild.id).stats;
  const sub = interaction.options.getSubcommand();

  if (sub === 'serwer') {
    const c = guild.channels.cache;
    const humans = COUNTERS.humans.get(guild);
    return interaction.reply({ embeds: [embed()
      .setTitle(`📊 ${guild.name}`)
      .setThumbnail(guild.iconURL({ size: 256 }))
      .addFields(
        { name: '👥 Członkowie', value: `${guild.memberCount}\n👤 ${humans} · 🤖 ${COUNTERS.bots.get(guild)}`, inline: true },
        { name: '💬 Kanały', value: `${c.filter((x) => x.type === ChannelType.GuildText).size} tekstowych\n${c.filter((x) => x.type === ChannelType.GuildVoice).size} głosowych`, inline: true },
        { name: '🎭 Role', value: String(guild.roles.cache.size - 1), inline: true },
        { name: '🚀 Boosty', value: `${guild.premiumSubscriptionCount ?? 0} (poziom ${guild.premiumTier})`, inline: true },
        { name: '😀 Emoji', value: String(guild.emojis.cache.size), inline: true },
        { name: '👑 Właściciel', value: `<@${guild.ownerId}>`, inline: true },
        { name: '📅 Utworzono', value: `${ts(guild.createdAt, 'D')} (${ts(guild.createdAt, 'R')})` },
      )
      .setFooter({ text: `ID: ${guild.id}` })] });
  }

  if (!requirePerm(interaction)) return;
  if (sub === 'kanaly') {
    if (cfg.categoryId && guild.channels.cache.has(cfg.categoryId)) return fail(interaction, 'Kanały statystyk już istnieją. Usuń je najpierw: `/statystyki usun`.');
    await interaction.deferReply({ flags: 64 });
    const deny = [{ id: guild.roles.everyone.id, deny: [PermissionFlagsBits.Connect] },
      { id: interaction.client.user.id, allow: [PermissionFlagsBits.Connect, PermissionFlagsBits.ManageChannels, PermissionFlagsBits.ViewChannel] }];
    const category = await guild.channels.create({ name: '📊 Statystyki', type: ChannelType.GuildCategory, position: 0, permissionOverwrites: deny });
    cfg.categoryId = category.id;
    cfg.channels = {};
    for (const [key, counter] of Object.entries(COUNTERS)) {
      const ch = await guild.channels.create({
        name: `${counter.label}: ${counter.get(guild)}`, type: ChannelType.GuildVoice, parent: category.id, permissionOverwrites: deny,
      });
      cfg.channels[key] = ch.id;
    }
    db.save();
    return interaction.editReply('✅ Utworzono kanały statystyk. Odświeżają się automatycznie co 10 minut.');
  }

  // usun
  await interaction.deferReply({ flags: 64 });
  for (const id of [...Object.values(cfg.channels), cfg.categoryId]) {
    if (id) await guild.channels.cache.get(id)?.delete('Usunięcie statystyk').catch(() => null);
  }
  cfg.categoryId = null; cfg.channels = {};
  db.save();
  return interaction.editReply('🗑️ Usunięto kanały statystyk.');
}

async function init(client) {
  // Wczytanie listy członków, by liczyć ludzi i boty.
  for (const guild of client.guilds.cache.values()) {
    if (db.guild(guild.id).stats.categoryId) await guild.members.fetch().catch(() => null);
  }
  const tick = () => {
    for (const guild of client.guilds.cache.values()) {
      if (db.guild(guild.id).stats.categoryId) update(guild).catch((e) => console.error('[statystyki]', e));
    }
  };
  tick();
  setInterval(tick, INTERVAL);
}

module.exports = { name: 'Statystyki', commands: [{ data: command, execute }], init };
