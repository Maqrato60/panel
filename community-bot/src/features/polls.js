'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, InteractionContextType, ActionRowBuilder, ButtonBuilder, ButtonStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, parseDuration, ts, progressBar } = require('../lib/utils');

const NUM = ['1️⃣', '2️⃣', '3️⃣', '4️⃣', '5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟'];

function tally(poll) {
  const counts = poll.options.map(() => 0);
  for (const choices of Object.values(poll.votes)) for (const c of choices) counts[c] += 1;
  return counts;
}

function build(poll) {
  const counts = tally(poll);
  const voters = Object.keys(poll.votes).length;
  const total = counts.reduce((a, b) => a + b, 0);
  const max = Math.max(...counts);
  const lines = poll.options.map((opt, i) => {
    const pct = total ? Math.round((counts[i] / total) * 100) : 0;
    const win = poll.ended && counts[i] === max && max > 0 ? ' 🏆' : '';
    return `${NUM[i]} **${opt}**${win}\n${progressBar(counts[i], total || 1)} ${pct}% (${counts[i]})`;
  });
  const e = embed(poll.ended ? COLORS.muted : COLORS.info)
    .setTitle(`📊 ${poll.question}`)
    .setDescription(lines.join('\n\n'))
    .addFields(
      { name: 'Głosujących', value: String(voters), inline: true },
      { name: 'Typ', value: poll.multiple ? 'wielokrotny wybór' : 'jeden wybór', inline: true },
      { name: poll.ended ? 'Zakończona' : 'Koniec', value: poll.endsAt ? ts(poll.endsAt, 'R') : (poll.ended ? 'ręcznie' : 'bez limitu'), inline: true },
    )
    .setFooter({ text: `Autor: ${poll.authorTag}` });
  const rows = [];
  for (let i = 0; i < poll.options.length; i += 5) {
    rows.push(new ActionRowBuilder().addComponents(poll.options.slice(i, i + 5).map((opt, j) => new ButtonBuilder()
      .setCustomId(`poll:vote:${i + j}`).setEmoji(NUM[i + j]).setStyle(ButtonStyle.Secondary).setDisabled(poll.ended))));
  }
  return { embeds: [e], components: rows };
}

async function finish(client, guildId, messageId) {
  const poll = db.guild(guildId).polls[messageId];
  if (!poll || poll.ended) return;
  poll.ended = true;
  db.save();
  const channel = await client.channels.fetch(poll.channelId).catch(() => null);
  const msg = channel && await channel.messages.fetch(messageId).catch(() => null);
  if (msg) await msg.edit(build(poll)).catch(() => null);
}

const command = new SlashCommandBuilder()
  .setName('ankieta')
  .setDescription('Ankiety')
  .setContexts(InteractionContextType.Guild)
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageMessages)
  .addSubcommand((s) => s.setName('utworz').setDescription('Utwórz ankietę')
    .addStringOption((o) => o.setName('pytanie').setDescription('Pytanie').setRequired(true).setMaxLength(250))
    .addStringOption((o) => o.setName('opcje').setDescription('Opcje oddzielone znakiem | (2–10), np. Tak | Nie | Nie wiem').setRequired(true))
    .addStringOption((o) => o.setName('czas').setDescription('Czas trwania, np. 1h, 1d (puste = bez limitu)'))
    .addBooleanOption((o) => o.setName('wielokrotny').setDescription('Czy można wybrać kilka opcji')))
  .addSubcommand((s) => s.setName('zakoncz').setDescription('Zakończ ankietę')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości ankiety').setRequired(true)));

async function execute(interaction) {
  const polls = db.guild(interaction.guildId).polls;
  if (interaction.options.getSubcommand() === 'zakoncz') {
    const id = interaction.options.getString('wiadomosc_id').trim();
    if (!polls[id] || polls[id].ended) return fail(interaction, 'Nie znaleziono aktywnej ankiety o tym ID.');
    await finish(interaction.client, interaction.guildId, id);
    return ok(interaction, 'Ankieta zakończona.');
  }
  const options = interaction.options.getString('opcje').split('|').map((s) => s.trim()).filter(Boolean);
  if (options.length < 2 || options.length > 10) return fail(interaction, 'Podaj od 2 do 10 opcji oddzielonych znakiem `|`.');
  if (options.some((o) => o.length > 100)) return fail(interaction, 'Każda opcja może mieć maksymalnie 100 znaków.');
  const czas = interaction.options.getString('czas');
  const ms = czas ? parseDuration(czas) : null;
  if (czas && (!ms || ms > 30 * 86400e3)) return fail(interaction, 'Niepoprawny czas (maks. 30d), np. `1h`, `2d`.');
  const poll = {
    channelId: interaction.channelId,
    question: interaction.options.getString('pytanie'),
    options,
    multiple: interaction.options.getBoolean('wielokrotny') ?? false,
    endsAt: ms ? Date.now() + ms : null,
    authorTag: interaction.user.tag,
    votes: {},
    ended: false,
  };
  await interaction.reply(build(poll));
  const msg = await interaction.fetchReply();
  polls[msg.id] = poll;
  db.save();
}

const components = {
  async poll(interaction, [, idxStr]) {
    const poll = db.guild(interaction.guildId).polls[interaction.message.id];
    if (!poll || poll.ended) return fail(interaction, 'Ta ankieta jest zakończona.');
    const idx = Number(idxStr);
    const uid = interaction.user.id;
    const mine = poll.votes[uid] ?? [];
    let next;
    if (mine.includes(idx)) next = mine.filter((c) => c !== idx);
    else next = poll.multiple ? [...mine, idx] : [idx];
    if (next.length) poll.votes[uid] = next; else delete poll.votes[uid];
    db.save();
    await interaction.update(build(poll));
    return ephemeral(interaction, next.length
      ? `🗳️ Twój głos: ${next.map((c) => `**${poll.options[c]}**`).join(', ')}`
      : '🗳️ Wycofano Twój głos.');
  },
};

function init(client) {
  setInterval(() => {
    const now = Date.now();
    for (const guildId of db.allGuildIds()) {
      if (!client.guilds.cache.has(guildId)) continue;
      const polls = db.guild(guildId).polls;
      for (const [id, p] of Object.entries(polls)) {
        if (!p.ended && p.endsAt && p.endsAt <= now) finish(client, guildId, id).catch((e) => console.error('[ankiety]', e));
      }
    }
  }, 15e3);
}

module.exports = { name: 'Ankiety', commands: [{ data: command, execute }], components, init };
