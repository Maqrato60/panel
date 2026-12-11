'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, fill } = require('../lib/utils');

const MODES = { contains: 'zawiera', exact: 'dokładnie', starts: 'zaczyna się od' };
const COOLDOWN = 5e3;
const lastUsed = new Map(); // `${channelId}:${trigger}` -> timestamp

function matches(content, { trigger, mode }) {
  const c = content.toLowerCase().trim();
  if (mode === 'exact') return c === trigger;
  if (mode === 'starts') return c.startsWith(trigger);
  // „zawiera” – jako całe słowo/fraza, żeby „hej” nie łapało „chejter”.
  const escaped = trigger.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(^|[^\\p{L}\\p{N}])${escaped}($|[^\\p{L}\\p{N}])`, 'u').test(c);
}

const command = new SlashCommandBuilder()
  .setName('autoodpowiedzi')
  .setDescription('Automatyczne odpowiedzi na wiadomości')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('dodaj').setDescription('Dodaj automatyczną odpowiedź')
    .addStringOption((o) => o.setName('wyzwalacz').setDescription('Słowo lub fraza').setRequired(true).setMaxLength(100))
    .addStringOption((o) => o.setName('odpowiedz').setDescription('Odpowiedź ({user}, {server}…, \\n = nowa linia)').setRequired(true).setMaxLength(2000))
    .addStringOption((o) => o.setName('tryb').setDescription('Kiedy reagować (domyślnie: zawiera)').addChoices(
      { name: 'Wiadomość zawiera frazę', value: 'contains' },
      { name: 'Wiadomość jest dokładnie frazą', value: 'exact' },
      { name: 'Wiadomość zaczyna się od frazy', value: 'starts' },
    )))
  .addSubcommand((s) => s.setName('usun').setDescription('Usuń automatyczną odpowiedź')
    .addStringOption((o) => o.setName('wyzwalacz').setDescription('Wyzwalacz').setRequired(true).setAutocomplete(true)))
  .addSubcommand((s) => s.setName('lista').setDescription('Lista automatycznych odpowiedzi'));

async function execute(interaction) {
  const list = db.guild(interaction.guildId).autoResponses;
  const sub = interaction.options.getSubcommand();
  if (sub === 'dodaj') {
    const trigger = interaction.options.getString('wyzwalacz').toLowerCase().trim();
    if (list.length >= 100) return fail(interaction, 'Osiągnięto limit 100 automatycznych odpowiedzi.');
    const entry = {
      trigger,
      response: interaction.options.getString('odpowiedz').replace(/\\n/g, '\n'),
      mode: interaction.options.getString('tryb') ?? 'contains',
    };
    const idx = list.findIndex((r) => r.trigger === trigger);
    if (idx !== -1) list[idx] = entry; else list.push(entry);
    db.save();
    return ok(interaction, `${idx !== -1 ? 'Zaktualizowano' : 'Dodano'} odpowiedź na **${trigger}** (${MODES[entry.mode]}).`);
  }
  if (sub === 'usun') {
    const trigger = interaction.options.getString('wyzwalacz').toLowerCase().trim();
    const idx = list.findIndex((r) => r.trigger === trigger);
    if (idx === -1) return fail(interaction, 'Nie ma takiego wyzwalacza.');
    list.splice(idx, 1);
    db.save();
    return ok(interaction, `Usunięto odpowiedź na **${trigger}**.`);
  }
  return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('💬 Automatyczne odpowiedzi').setDescription(
    list.map((r) => `**${r.trigger}** (${MODES[r.mode]}) → ${r.response.slice(0, 80)}${r.response.length > 80 ? '…' : ''}`).join('\n') || 'Brak automatycznych odpowiedzi.',
  )] });
}

async function autocomplete(interaction) {
  const q = interaction.options.getFocused().toLowerCase();
  const list = db.guild(interaction.guildId).autoResponses;
  await interaction.respond(list.filter((r) => r.trigger.includes(q)).slice(0, 25).map((r) => ({ name: r.trigger, value: r.trigger })));
}

const events = {
  async [Events.MessageCreate](message) {
    if (!message.guild || message.author.bot || !message.content) return;
    const g = db.guild(message.guild.id);
    // Nie przeszkadzamy w grach.
    if (message.channelId === g.counting.channelId || message.channelId === g.lastLetter.channelId) return;
    const hit = g.autoResponses.find((r) => matches(message.content, r));
    if (!hit) return;
    const key = `${message.channelId}:${hit.trigger}`;
    if (Date.now() - (lastUsed.get(key) ?? 0) < COOLDOWN) return;
    lastUsed.set(key, Date.now());
    await message.reply({ content: fill(hit.response, message.member), allowedMentions: { users: [message.author.id] } }).catch(() => null);
  },
};

module.exports = { name: 'Automatyczne Odpowiedzi', commands: [{ data: command, execute, autocomplete }], events };
