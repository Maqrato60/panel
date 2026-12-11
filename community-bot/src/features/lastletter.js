'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, tempMessage } = require('../lib/utils');

// Na te litery praktycznie nie zaczynają się polskie słowa – wtedy liczy się poprzednia litera.
const SKIP = new Set(['ą', 'ę', 'ń', 'y']);
const MAX_USED = 5000;

function requiredLetter(word) {
  for (let i = word.length - 1; i >= 0; i--) if (!SKIP.has(word[i])) return word[i];
  return word[word.length - 1];
}

const command = new SlashCommandBuilder()
  .setName('ostatnia-litera')
  .setDescription('Gra „Ostatnia litera”')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Ustaw kanał gry')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText).setRequired(true)))
  .addSubcommand((s) => s.setName('reset').setDescription('Zacznij grę od nowa'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz grę'));

const RULES = 'Napisz słowo zaczynające się na **ostatnią literę** poprzedniego słowa.\n• jedno słowo, min. 2 litery\n• słowa nie mogą się powtarzać\n• nie można pisać dwa razy z rzędu\n• gdy słowo kończy się na ą, ę, ń lub y – liczy się wcześniejsza litera';

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).lastLetter;
  const sub = interaction.options.getSubcommand();
  if (sub === 'wylacz') { cfg.channelId = null; db.save(); return ok(interaction, 'Gra wyłączona.'); }
  if (sub === 'ustaw') cfg.channelId = interaction.options.getChannel('kanal').id;
  if (!cfg.channelId) return fail(interaction, 'Najpierw ustaw kanał: `/ostatnia-litera ustaw`.');
  Object.assign(cfg, { lastWord: null, lastUserId: null, used: [] });
  db.save();
  const channel = await interaction.guild.channels.fetch(cfg.channelId).catch(() => null);
  await channel?.send({ embeds: [embed().setTitle('🔤 Ostatnia litera – nowa gra!').setDescription(`${RULES}\n\nZaczyna ktokolwiek – napisz dowolne słowo!`)] });
  return ok(interaction, `Gra ${sub === 'ustaw' ? 'ustawiona' : 'zresetowana'} na <#${cfg.channelId}>.`);
}

const events = {
  async [Events.MessageCreate](message) {
    if (!message.guild || message.author.bot) return;
    const cfg = db.guild(message.guild.id).lastLetter;
    if (message.channelId !== cfg.channelId) return;

    const word = message.content.trim().toLowerCase();
    const reject = async (reason) => {
      await message.delete().catch(() => null);
      await tempMessage(message.channel, { content: `${message.author}`, embeds: [embed(COLORS.error).setDescription(`❌ ${reason}`)] }, 5000);
    };

    if (!/^[\p{L}-]{2,}$/u.test(word)) return reject('Napisz jedno słowo (same litery, min. 2).');
    if (cfg.lastUserId === message.author.id) return reject('Poczekaj, aż ktoś inny napisze słowo.');
    if (cfg.lastWord) {
      const need = requiredLetter(cfg.lastWord);
      if (word[0] !== need) return reject(`Słowo musi zaczynać się na **${need.toUpperCase()}** (poprzednie: **${cfg.lastWord}**).`);
    }
    if (cfg.used.includes(word)) return reject(`Słowo **${word}** już było!`);

    cfg.lastWord = word;
    cfg.lastUserId = message.author.id;
    cfg.used.push(word);
    if (cfg.used.length > MAX_USED) cfg.used.splice(0, cfg.used.length - MAX_USED);
    db.save();
    await message.react('✅').catch(() => null);
  },
};

module.exports = { name: 'Ostatnia Litera', commands: [{ data: command, execute }], events };
