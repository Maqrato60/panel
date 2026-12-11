'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType } = require('discord.js');
const db = require('../lib/db');
const {
  embed, COLORS, ok, fail, ephemeral, sendLog, parseDuration, formatDuration, canModerate, ts,
} = require('../lib/utils');

const MAX_TIMEOUT = 28 * 86400e3;

const base = (name, description, perm) => new SlashCommandBuilder()
  .setName(name).setDescription(description)
  .setDefaultMemberPermissions(perm)
  .setContexts(InteractionContextType.Guild);
const userOpt = (o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true);
const reasonOpt = (o) => o.setName('powod').setDescription('Powód').setMaxLength(500);

async function logAction(interaction, action, color, target, reason, extra = []) {
  await sendLog(interaction.guild, embed(color).setTitle(`🔨 ${action}`).addFields(
    { name: 'Użytkownik', value: `${target} (${target.tag ?? target.user?.tag ?? target.id})`, inline: true },
    { name: 'Moderator', value: `${interaction.user}`, inline: true },
    ...extra,
    { name: 'Powód', value: reason || 'Nie podano' },
  ));
}

async function dm(user, guild, action, reason, extra = '') {
  await user.send({ embeds: [embed(COLORS.warn).setDescription(
    `Zostałeś **${action}** na serwerze **${guild.name}**.${extra}\n**Powód:** ${reason || 'Nie podano'}`,
  )] }).catch(() => null);
}

/** Wspólna walidacja celu akcji. Zwraca member (lub null gdy go nie ma na serwerze) albo false przy błędzie. */
async function resolveTarget(interaction, { requireMember = true } = {}) {
  const user = interaction.options.getUser('uzytkownik');
  const member = await interaction.guild.members.fetch(user.id).catch(() => null);
  if (requireMember && !member) { fail(interaction, 'Tego użytkownika nie ma na serwerze.'); return false; }
  if (user.id === interaction.user.id) { fail(interaction, 'Nie możesz użyć tej komendy na sobie.'); return false; }
  if (user.id === interaction.client.user.id) { fail(interaction, 'Nie mogę ukarać samego siebie.'); return false; }
  if (member && !canModerate(interaction.member, member)) { fail(interaction, 'Ten użytkownik ma rolę równą lub wyższą od Twojej.'); return false; }
  return { user, member };
}

const handlers = {
  async ban(i) {
    const t = await resolveTarget(i, { requireMember: false }); if (!t) return;
    if (t.member && !t.member.bannable) return fail(i, 'Nie mogę zbanować tego użytkownika (hierarchia ról).');
    const reason = i.options.getString('powod');
    const days = i.options.getInteger('usun_wiadomosci') ?? 0;
    if (t.member) await dm(t.user, i.guild, 'zbanowany', reason);
    await i.guild.members.ban(t.user.id, { reason: `${i.user.tag}: ${reason ?? 'brak powodu'}`, deleteMessageSeconds: days * 86400 });
    await logAction(i, 'Ban', COLORS.error, t.user, reason);
    return i.reply({ embeds: [embed(COLORS.error).setDescription(`🔨 **${t.user.tag}** został zbanowany.\n**Powód:** ${reason || 'Nie podano'}`)] });
  },

  async unban(i) {
    const id = i.options.getString('id').replace(/\D/g, '');
    const reason = i.options.getString('powod');
    const ban = await i.guild.bans.fetch(id).catch(() => null);
    if (!ban) return fail(i, 'Ten użytkownik nie jest zbanowany.');
    await i.guild.members.unban(id, `${i.user.tag}: ${reason ?? 'brak powodu'}`);
    await logAction(i, 'Unban', COLORS.success, ban.user, reason);
    return i.reply({ embeds: [embed(COLORS.success).setDescription(`✅ Odbanowano **${ban.user.tag}**.`)] });
  },

  async kick(i) {
    const t = await resolveTarget(i); if (!t) return;
    if (!t.member.kickable) return fail(i, 'Nie mogę wyrzucić tego użytkownika (hierarchia ról).');
    const reason = i.options.getString('powod');
    await dm(t.user, i.guild, 'wyrzucony', reason);
    await t.member.kick(`${i.user.tag}: ${reason ?? 'brak powodu'}`);
    await logAction(i, 'Kick', COLORS.warn, t.user, reason);
    return i.reply({ embeds: [embed(COLORS.warn).setDescription(`👢 **${t.user.tag}** został wyrzucony.\n**Powód:** ${reason || 'Nie podano'}`)] });
  },

  async wycisz(i) {
    const t = await resolveTarget(i); if (!t) return;
    const ms = parseDuration(i.options.getString('czas'));
    if (!ms || ms > MAX_TIMEOUT) return fail(i, 'Podaj poprawny czas, np. `10m`, `2h`, `1d` (maks. 28 dni).');
    if (!t.member.moderatable) return fail(i, 'Nie mogę wyciszyć tego użytkownika (hierarchia ról).');
    const reason = i.options.getString('powod');
    await t.member.timeout(ms, `${i.user.tag}: ${reason ?? 'brak powodu'}`);
    await dm(t.user, i.guild, 'wyciszony', reason, ` Czas: **${formatDuration(ms)}**.`);
    await logAction(i, 'Wyciszenie', COLORS.warn, t.user, reason, [{ name: 'Czas', value: formatDuration(ms), inline: true }]);
    return i.reply({ embeds: [embed(COLORS.warn).setDescription(`🔇 **${t.user.tag}** wyciszony na **${formatDuration(ms)}** (do ${ts(Date.now() + ms)}).\n**Powód:** ${reason || 'Nie podano'}`)] });
  },

  async odcisz(i) {
    const t = await resolveTarget(i); if (!t) return;
    if (!t.member.isCommunicationDisabled()) return fail(i, 'Ten użytkownik nie jest wyciszony.');
    await t.member.timeout(null, `${i.user.tag}: zdjęcie wyciszenia`);
    await logAction(i, 'Zdjęcie wyciszenia', COLORS.success, t.user, i.options.getString('powod'));
    return i.reply({ embeds: [embed(COLORS.success).setDescription(`🔊 Zdjęto wyciszenie z **${t.user.tag}**.`)] });
  },

  async ostrzez(i) {
    const t = await resolveTarget(i); if (!t) return;
    const reason = i.options.getString('powod', true);
    const warns = db.guild(i.guildId).moderation.warns;
    (warns[t.user.id] ??= []).push({ reason, modId: i.user.id, at: Date.now() });
    db.save();
    const count = warns[t.user.id].length;
    await dm(t.user, i.guild, 'ostrzeżony', reason, ` To Twoje **${count}.** ostrzeżenie.`);
    await logAction(i, 'Ostrzeżenie', COLORS.warn, t.user, reason, [{ name: 'Liczba ostrzeżeń', value: String(count), inline: true }]);
    return i.reply({ embeds: [embed(COLORS.warn).setDescription(`⚠️ **${t.user.tag}** otrzymał ostrzeżenie (łącznie: **${count}**).\n**Powód:** ${reason}`)] });
  },

  async ostrzezenia(i) {
    const user = i.options.getUser('uzytkownik');
    const list = db.guild(i.guildId).moderation.warns[user.id] ?? [];
    const e = embed(COLORS.warn).setTitle(`⚠️ Ostrzeżenia – ${user.tag}`).setThumbnail(user.displayAvatarURL());
    if (!list.length) e.setDescription('Brak ostrzeżeń. 😇');
    else e.setDescription(list.slice(-15).map((w, idx) => `**${list.length - Math.min(15, list.length) + idx + 1}.** ${w.reason}\n└ <@${w.modId}> · ${ts(w.at, 'R')}`).join('\n'));
    return ephemeral(i, { embeds: [e] });
  },

  async 'usun-ostrzezenie'(i) {
    const user = i.options.getUser('uzytkownik');
    const nr = i.options.getInteger('numer');
    const warns = db.guild(i.guildId).moderation.warns;
    const list = warns[user.id] ?? [];
    if (!list.length) return fail(i, 'Ten użytkownik nie ma ostrzeżeń.');
    if (nr == null) { delete warns[user.id]; db.save(); return ok(i, `Usunięto wszystkie ostrzeżenia **${user.tag}**.`); }
    if (nr < 1 || nr > list.length) return fail(i, `Podaj numer od 1 do ${list.length}.`);
    const [removed] = list.splice(nr - 1, 1);
    if (!list.length) delete warns[user.id];
    db.save();
    return ok(i, `Usunięto ostrzeżenie nr ${nr} (${removed.reason}) użytkownika **${user.tag}**.`);
  },

  async wyczysc(i) {
    const amount = i.options.getInteger('ilosc');
    const user = i.options.getUser('uzytkownik');
    await i.deferReply({ flags: 64 });
    let messages = await i.channel.messages.fetch({ limit: 100 });
    if (user) messages = messages.filter((m) => m.author.id === user.id);
    const toDelete = [...messages.values()].slice(0, amount);
    const deleted = await i.channel.bulkDelete(toDelete, true);
    await sendLog(i.guild, embed(COLORS.info).setTitle('🧹 Czyszczenie wiadomości')
      .setDescription(`${i.user} usunął **${deleted.size}** wiadomości na ${i.channel}${user ? ` (od ${user})` : ''}.`));
    return i.editReply({ content: `🧹 Usunięto **${deleted.size}** wiadomości.${deleted.size < toDelete.length ? ' (Wiadomości starszych niż 14 dni Discord nie pozwala usuwać masowo).' : ''}` });
  },

  async slowmode(i) {
    const seconds = i.options.getInteger('sekundy');
    const channel = i.options.getChannel('kanal') ?? i.channel;
    await channel.setRateLimitPerUser(seconds, `${i.user.tag}`);
    return ok(i, seconds ? `Tryb powolny na ${channel}: **${seconds} s**.` : `Wyłączono tryb powolny na ${channel}.`);
  },

  async zablokuj(i) {
    const channel = i.options.getChannel('kanal') ?? i.channel;
    await channel.permissionOverwrites.edit(i.guild.roles.everyone, { SendMessages: false, SendMessagesInThreads: false, AddReactions: false });
    await sendLog(i.guild, embed(COLORS.warn).setTitle('🔒 Zablokowano kanał').setDescription(`${channel} przez ${i.user}`));
    return i.reply({ embeds: [embed(COLORS.warn).setDescription(`🔒 Kanał ${channel} został zablokowany.${i.options.getString('powod') ? `\n**Powód:** ${i.options.getString('powod')}` : ''}`)] });
  },

  async odblokuj(i) {
    const channel = i.options.getChannel('kanal') ?? i.channel;
    await channel.permissionOverwrites.edit(i.guild.roles.everyone, { SendMessages: null, SendMessagesInThreads: null, AddReactions: null });
    await sendLog(i.guild, embed(COLORS.success).setTitle('🔓 Odblokowano kanał').setDescription(`${channel} przez ${i.user}`));
    return i.reply({ embeds: [embed(COLORS.success).setDescription(`🔓 Kanał ${channel} został odblokowany.`)] });
  },
};

const P = PermissionFlagsBits;
const textChannel = (o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText);
const defs = [
  base('ban', 'Zbanuj użytkownika', P.BanMembers).addUserOption(userOpt).addStringOption(reasonOpt)
    .addIntegerOption((o) => o.setName('usun_wiadomosci').setDescription('Usuń jego wiadomości z ostatnich X dni (0–7)').setMinValue(0).setMaxValue(7)),
  base('unban', 'Odbanuj użytkownika', P.BanMembers)
    .addStringOption((o) => o.setName('id').setDescription('ID użytkownika').setRequired(true)).addStringOption(reasonOpt),
  base('kick', 'Wyrzuć użytkownika', P.KickMembers).addUserOption(userOpt).addStringOption(reasonOpt),
  base('wycisz', 'Wycisz użytkownika (timeout)', P.ModerateMembers).addUserOption(userOpt)
    .addStringOption((o) => o.setName('czas').setDescription('Np. 10m, 1h, 1d (maks. 28d)').setRequired(true)).addStringOption(reasonOpt),
  base('odcisz', 'Zdejmij wyciszenie', P.ModerateMembers).addUserOption(userOpt).addStringOption(reasonOpt),
  base('ostrzez', 'Daj ostrzeżenie', P.ModerateMembers).addUserOption(userOpt)
    .addStringOption((o) => o.setName('powod').setDescription('Powód').setRequired(true).setMaxLength(500)),
  base('ostrzezenia', 'Pokaż ostrzeżenia użytkownika', P.ModerateMembers).addUserOption(userOpt),
  base('usun-ostrzezenie', 'Usuń ostrzeżenie (lub wszystkie)', P.ModerateMembers).addUserOption(userOpt)
    .addIntegerOption((o) => o.setName('numer').setDescription('Numer ostrzeżenia – puste = usuń wszystkie').setMinValue(1)),
  base('wyczysc', 'Usuń wiadomości z kanału', P.ManageMessages)
    .addIntegerOption((o) => o.setName('ilosc').setDescription('Ile wiadomości (1–100)').setMinValue(1).setMaxValue(100).setRequired(true))
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Tylko wiadomości tej osoby')),
  base('slowmode', 'Ustaw tryb powolny', P.ManageChannels)
    .addIntegerOption((o) => o.setName('sekundy').setDescription('0 = wyłącz, maks. 21600').setMinValue(0).setMaxValue(21600).setRequired(true))
    .addChannelOption(textChannel),
  base('zablokuj', 'Zablokuj pisanie na kanale', P.ManageChannels).addChannelOption(textChannel).addStringOption(reasonOpt),
  base('odblokuj', 'Odblokuj pisanie na kanale', P.ManageChannels).addChannelOption(textChannel),
];

module.exports = {
  name: 'Komendy moderacyjne',
  commands: defs.map((data) => ({ data, execute: handlers[data.name] })),
};
