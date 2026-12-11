'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, progressBar } = require('../lib/utils');

const COOLDOWN = 60e3;
const xpForLevel = (lvl) => 5 * lvl * lvl + 50 * lvl + 100; // XP potrzebne, by z poziomu lvl przejść na lvl+1

function levelFromXp(xp) {
  let level = 0; let rest = xp;
  while (rest >= xpForLevel(level)) { rest -= xpForLevel(level); level += 1; }
  return { level, current: rest, needed: xpForLevel(level) };
}

function rankOf(users, id) {
  const sorted = Object.entries(users).sort((a, b) => b[1].xp - a[1].xp);
  return sorted.findIndex(([uid]) => uid === id) + 1;
}

async function applyRewards(member, level, rewards) {
  const toAdd = Object.entries(rewards).filter(([lvl]) => Number(lvl) <= level).map(([, roleId]) => roleId)
    .filter((id) => !member.roles.cache.has(id) && member.guild.roles.cache.has(id));
  if (toAdd.length) await member.roles.add(toAdd, 'Nagroda za poziom').catch(() => null);
}

const userCmd = new SlashCommandBuilder()
  .setName('poziom').setDescription('Pokaż poziom i XP').setContexts(InteractionContextType.Guild)
  .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik (domyślnie Ty)'));

const topCmd = new SlashCommandBuilder()
  .setName('ranking').setDescription('Ranking poziomów serwera').setContexts(InteractionContextType.Guild);

const adminCmd = new SlashCommandBuilder()
  .setName('poziomy').setDescription('Konfiguracja systemu poziomów')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('wlacz').setDescription('Włącz system poziomów'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz system poziomów'))
  .addSubcommand((s) => s.setName('kanal').setDescription('Kanał ogłoszeń o awansie (puste = kanał wiadomości)')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('nagroda-dodaj').setDescription('Rola za osiągnięcie poziomu')
    .addIntegerOption((o) => o.setName('poziom').setDescription('Poziom').setMinValue(1).setMaxValue(500).setRequired(true))
    .addRoleOption((o) => o.setName('rola').setDescription('Rola').setRequired(true)))
  .addSubcommand((s) => s.setName('nagroda-usun').setDescription('Usuń nagrodę za poziom')
    .addIntegerOption((o) => o.setName('poziom').setDescription('Poziom').setMinValue(1).setRequired(true)))
  .addSubcommand((s) => s.setName('nagrody').setDescription('Lista nagród'))
  .addSubcommand((s) => s.setName('dodaj-xp').setDescription('Dodaj/odejmij XP')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true))
    .addIntegerOption((o) => o.setName('xp').setDescription('Ilość XP (może być ujemna)').setRequired(true)))
  .addSubcommand((s) => s.setName('reset').setDescription('Wyzeruj poziom użytkownika')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true)));

async function showLevel(interaction) {
  const user = interaction.options.getUser('uzytkownik') ?? interaction.user;
  if (user.bot) return fail(interaction, 'Boty nie zdobywają XP.');
  const cfg = db.guild(interaction.guildId).levels;
  const data = cfg.users[user.id] ?? { xp: 0 };
  const { level, current, needed } = levelFromXp(data.xp);
  const rank = cfg.users[user.id] ? rankOf(cfg.users, user.id) : '—';
  return interaction.reply({ embeds: [embed()
    .setAuthor({ name: user.tag, iconURL: user.displayAvatarURL() })
    .setThumbnail(user.displayAvatarURL({ size: 256 }))
    .addFields(
      { name: 'Poziom', value: `**${level}**`, inline: true },
      { name: 'Miejsce', value: `**#${rank}**`, inline: true },
      { name: 'Łączne XP', value: `**${data.xp}**`, inline: true },
      { name: `Postęp do poziomu ${level + 1}`, value: `${progressBar(current, needed, 16)} ${current}/${needed} XP` },
    )] });
}

async function showTop(interaction) {
  const users = db.guild(interaction.guildId).levels.users;
  const top = Object.entries(users).sort((a, b) => b[1].xp - a[1].xp).slice(0, 10);
  const medals = ['🥇', '🥈', '🥉'];
  const lines = top.map(([id, d], i) => `${medals[i] ?? `**${i + 1}.**`} <@${id}> · poziom **${levelFromXp(d.xp).level}** · ${d.xp} XP`);
  const myRank = users[interaction.user.id] ? rankOf(users, interaction.user.id) : null;
  return interaction.reply({ embeds: [embed().setTitle(`🏆 Ranking – ${interaction.guild.name}`)
    .setDescription(lines.join('\n') || 'Nikt jeszcze nie zdobył XP.')
    .setFooter({ text: myRank ? `Twoje miejsce: #${myRank}` : 'Pisz na czacie, aby zdobywać XP!' })] });
}

async function adminExecute(interaction) {
  const cfg = db.guild(interaction.guildId).levels;
  const sub = interaction.options.getSubcommand();
  switch (sub) {
    case 'wlacz': case 'wylacz':
      cfg.enabled = sub === 'wlacz'; db.save();
      return ok(interaction, `System poziomów ${cfg.enabled ? 'włączony' : 'wyłączony'}.`);
    case 'kanal':
      cfg.channelId = interaction.options.getChannel('kanal')?.id ?? null; db.save();
      return ok(interaction, cfg.channelId ? `Ogłoszenia o awansie na <#${cfg.channelId}>.` : 'Ogłoszenia o awansie na kanale, na którym ktoś pisze.');
    case 'nagroda-dodaj': {
      const role = interaction.options.getRole('rola');
      if (role.managed || role.position >= interaction.guild.members.me.roles.highest.position) return fail(interaction, 'Nie mogę nadawać tej roli – przenieś rolę bota wyżej.');
      cfg.rewards[interaction.options.getInteger('poziom')] = role.id; db.save();
      return ok(interaction, `Za poziom **${interaction.options.getInteger('poziom')}** – rola ${role}.`);
    }
    case 'nagroda-usun':
      delete cfg.rewards[interaction.options.getInteger('poziom')]; db.save();
      return ok(interaction, 'Usunięto nagrodę.');
    case 'nagrody':
      return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('🎁 Nagrody za poziomy').setDescription(
        Object.entries(cfg.rewards).sort((a, b) => a[0] - b[0]).map(([l, r]) => `Poziom **${l}** → <@&${r}>`).join('\n') || 'Brak nagród.',
      )] });
    case 'dodaj-xp': {
      const user = interaction.options.getUser('uzytkownik');
      const u = (cfg.users[user.id] ??= { xp: 0, last: 0 });
      u.xp = Math.max(0, u.xp + interaction.options.getInteger('xp')); db.save();
      const member = await interaction.guild.members.fetch(user.id).catch(() => null);
      const { level } = levelFromXp(u.xp);
      if (member) await applyRewards(member, level, cfg.rewards);
      return ok(interaction, `${user} ma teraz **${u.xp} XP** (poziom ${level}).`);
    }
    case 'reset':
      delete cfg.users[interaction.options.getUser('uzytkownik').id]; db.save();
      return ok(interaction, 'Wyzerowano poziom.');
    default: return null;
  }
}

const events = {
  async [Events.MessageCreate](message) {
    if (!message.guild || message.author.bot || !message.member) return;
    const cfg = db.guild(message.guild.id).levels;
    if (!cfg.enabled) return;
    const u = (cfg.users[message.author.id] ??= { xp: 0, last: 0 });
    if (Date.now() - u.last < COOLDOWN) return;
    const before = levelFromXp(u.xp).level;
    u.xp += 15 + Math.floor(Math.random() * 11);
    u.last = Date.now();
    db.save();
    const after = levelFromXp(u.xp).level;
    if (after <= before) return;

    await applyRewards(message.member, after, cfg.rewards);
    const reward = cfg.rewards[after];
    const channel = cfg.channelId ? await message.guild.channels.fetch(cfg.channelId).catch(() => null) : message.channel;
    await channel?.send({ embeds: [embed(COLORS.success).setDescription(
      `🎉 Gratulacje ${message.author}! Awansowałeś na poziom **${after}**!${reward ? `\n🎁 Nagroda: <@&${reward}>` : ''}`,
    )] }).catch(() => null);
  },
};

module.exports = {
  name: 'System Poziomów',
  commands: [{ data: userCmd, execute: showLevel }, { data: topCmd, execute: showTop }, { data: adminCmd, execute: adminExecute }],
  events,
  levelFromXp,
};
