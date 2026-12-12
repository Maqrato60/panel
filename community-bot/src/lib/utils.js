'use strict';
const { EmbedBuilder, MessageFlags, PermissionFlagsBits } = require('discord.js');
const db = require('./db');

const COLORS = {
  primary: 0xE91E63,
  success: 0x2ECC71,
  error: 0xE74C3C,
  warn: 0xF1C40F,
  info: 0x5865F2,
  muted: 0x2B2D31,
};

const embed = (color = COLORS.primary) => new EmbedBuilder().setColor(color).setTimestamp();
const okEmbed = (text) => embed(COLORS.success).setDescription(`✅ ${text}`);
const errEmbed = (text) => embed(COLORS.error).setDescription(`❌ ${text}`);

/** Odpowiedź widoczna tylko dla użytkownika (działa też po deferReply). */
async function ephemeral(interaction, content) {
  const payload = typeof content === 'string' ? { content } : content;
  if (interaction.deferred || interaction.replied) return interaction.followUp({ ...payload, flags: MessageFlags.Ephemeral });
  return interaction.reply({ ...payload, flags: MessageFlags.Ephemeral });
}
const ok = (i, text) => ephemeral(i, { embeds: [okEmbed(text)] });
const fail = (i, text) => ephemeral(i, { embeds: [errEmbed(text)] });

/** Sprawdza uprawnienie; jeśli brak – odpowiada błędem i zwraca false. */
function requirePerm(interaction, perm = PermissionFlagsBits.ManageGuild) {
  // botGranted: dostęp do komendy dała rola ustawiona przez /permisje.
  if (interaction.botGranted || interaction.memberPermissions?.has(perm)) return true;
  fail(interaction, 'Nie masz uprawnień do tej komendy.');
  return false;
}

const UNITS = { s: 1e3, m: 60e3, h: 3600e3, d: 86400e3, w: 604800e3 };
/** "1h30m", "2d", "45s" → milisekundy (lub null). */
function parseDuration(input) {
  if (!input) return null;
  const str = String(input).toLowerCase().replace(/\s+/g, '');
  const re = /(\d+)(s|m|h|d|w)/g;
  let total = 0; let consumed = 0; let m;
  while ((m = re.exec(str))) { total += Number(m[1]) * UNITS[m[2]]; consumed += m[0].length; }
  if (consumed !== str.length || total <= 0) return null;
  return total;
}

function formatDuration(ms) {
  const parts = [];
  const d = Math.floor(ms / 86400e3); ms %= 86400e3;
  const h = Math.floor(ms / 3600e3); ms %= 3600e3;
  const m = Math.floor(ms / 60e3); ms %= 60e3;
  const s = Math.floor(ms / 1e3);
  if (d) parts.push(`${d} d`);
  if (h) parts.push(`${h} godz.`);
  if (m) parts.push(`${m} min`);
  if (s && !d) parts.push(`${s} s`);
  return parts.join(' ') || '0 s';
}

const ts = (date, style = 'f') => `<t:${Math.floor(new Date(date).getTime() / 1000)}:${style}>`;

/** Podmienia {zmienne} w szablonie wiadomości. */
function fill(template, member) {
  if (!template) return '';
  const g = member.guild;
  const vars = {
    user: `<@${member.id}>`,
    'user.mention': `<@${member.id}>`,
    'user.name': member.user?.username ?? member.displayName,
    'user.tag': member.user?.tag ?? member.displayName,
    'user.id': member.id,
    server: g.name,
    memberCount: String(g.memberCount),
  };
  return template.replace(/\{([\w.]+)\}/g, (all, key) => vars[key] ?? all);
}

/** Wysyła embed do kanału logów (jeśli skonfigurowany). */
async function sendLog(guild, logEmbed) {
  const id = db.guild(guild.id).logs.channelId;
  if (!id) return;
  const channel = guild.channels.cache.get(id) ?? await guild.channels.fetch(id).catch(() => null);
  if (!channel?.isTextBased()) return;
  await channel.send({ embeds: [logEmbed] }).catch(() => null);
}

/** Wysyła wiadomość, która sama się usunie po `ms`. */
async function tempMessage(channel, payload, ms = 6000) {
  const msg = await channel.send(payload).catch(() => null);
  if (msg) setTimeout(() => msg.delete().catch(() => null), ms);
  return msg;
}

/** Czy moderator może działać na celu (hierarchia ról). */
function canModerate(moderator, target) {
  if (!target) return true;
  if (target.id === target.guild.ownerId) return false;
  if (moderator.id === moderator.guild.ownerId) return true;
  return moderator.roles.highest.position > target.roles.highest.position;
}

function progressBar(value, max, size = 12) {
  const ratio = max > 0 ? Math.min(1, value / max) : 0;
  const full = Math.round(ratio * size);
  return '▰'.repeat(full) + '▱'.repeat(size - full);
}

function pickRandom(arr, n) {
  const copy = [...arr];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy.slice(0, n);
}

/** Klucz emoji: ID dla własnych, znak dla unicode. */
function emojiKey(input) {
  const custom = /<a?:\w+:(\d+)>/.exec(input);
  return custom ? custom[1] : input.trim();
}

module.exports = {
  COLORS, embed, okEmbed, errEmbed, ephemeral, ok, fail, requirePerm,
  parseDuration, formatDuration, ts, fill, sendLog, tempMessage, canModerate,
  progressBar, pickRandom, emojiKey,
};
