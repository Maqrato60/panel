'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, tempMessage } = require('../lib/utils');

const command = new SlashCommandBuilder()
  .setName('liczenie')
  .setDescription('Gra „Liczymy”')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Ustaw kanał liczenia')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText).setRequired(true)))
  .addSubcommand((s) => s.setName('reset').setDescription('Zacznij od 1'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz liczenie'))
  .addSubcommand((s) => s.setName('status').setDescription('Aktualna liczba i rekord'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).counting;
  const sub = interaction.options.getSubcommand();
  if (sub === 'status') {
    return interaction.reply({ embeds: [embed(COLORS.info).setTitle('🔢 Liczymy').addFields(
      { name: 'Kanał', value: cfg.channelId ? `<#${cfg.channelId}>` : 'wyłączone', inline: true },
      { name: 'Następna liczba', value: String(cfg.current + 1), inline: true },
      { name: 'Rekord', value: String(cfg.record), inline: true },
    )] });
  }
  if (sub === 'wylacz') { cfg.channelId = null; db.save(); return ok(interaction, 'Liczenie wyłączone.'); }
  if (sub === 'ustaw') cfg.channelId = interaction.options.getChannel('kanal').id;
  if (!cfg.channelId) return fail(interaction, 'Najpierw ustaw kanał: `/liczenie ustaw`.');
  Object.assign(cfg, { current: 0, lastUserId: null, lastMessageId: null });
  db.save();
  const channel = await interaction.guild.channels.fetch(cfg.channelId).catch(() => null);
  await channel?.send({ embeds: [embed().setTitle('🔢 Liczymy!').setDescription('Piszcie kolejne liczby, zaczynając od **1**.\n• nie można pisać dwa razy z rzędu\n• pomyłka = zaczynamy od nowa!')] });
  return ok(interaction, `Liczenie ${sub === 'ustaw' ? 'ustawione' : 'zresetowane'} na <#${cfg.channelId}>.`);
}

const events = {
  async [Events.MessageCreate](message) {
    if (!message.guild || message.author.bot) return;
    const cfg = db.guild(message.guild.id).counting;
    if (message.channelId !== cfg.channelId) return;

    const text = message.content.trim().replace(/\s/g, '');
    if (!/^\d+$/.test(text)) {
      // Na kanale liczenia piszemy tylko liczby.
      await message.delete().catch(() => null);
      return;
    }
    const n = Number(text);
    const expected = cfg.current + 1;

    if (message.author.id === cfg.lastUserId) {
      await message.react('❌').catch(() => null);
      await message.channel.send({ embeds: [embed(COLORS.error).setDescription(
        `💥 ${message.author} napisał dwa razy z rzędu i zepsuł liczenie na **${cfg.current}**!\nZaczynamy od **1**. Rekord: **${cfg.record}**`,
      )] });
      Object.assign(cfg, { current: 0, lastUserId: null, lastMessageId: null });
      return db.save();
    }
    if (n !== expected) {
      await message.react('❌').catch(() => null);
      await message.channel.send({ embeds: [embed(COLORS.error).setDescription(
        `💥 ${message.author} zepsuł liczenie na **${cfg.current}**! Następna liczba to była **${expected}**.\nZaczynamy od **1**. Rekord: **${cfg.record}**`,
      )] });
      Object.assign(cfg, { current: 0, lastUserId: null, lastMessageId: null });
      return db.save();
    }

    cfg.current = n;
    cfg.lastUserId = message.author.id;
    cfg.lastMessageId = message.id;
    const newRecord = n > cfg.record;
    if (newRecord) cfg.record = n;
    db.save();
    await message.react(newRecord && n % 10 === 0 ? '🏆' : n % 100 === 0 ? '💯' : '✅').catch(() => null);
  },

  // Ktoś usunął ostatnią poprawną liczbę – przypomnij, jaka była.
  async [Events.MessageDelete](message) {
    if (!message.guild) return;
    const cfg = db.guild(message.guild.id).counting;
    if (message.channelId !== cfg.channelId || message.id !== cfg.lastMessageId) return;
    await tempMessage(message.channel, { embeds: [embed(COLORS.warn).setDescription(
      `⚠️ Ktoś usunął liczbę **${cfg.current}**${message.author ? ` (${message.author})` : ''}. Następna liczba: **${cfg.current + 1}**`,
    )] }, 15000);
  },
};

module.exports = { name: 'Liczymy', commands: [{ data: command, execute }], events };
