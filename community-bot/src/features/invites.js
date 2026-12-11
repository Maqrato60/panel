'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, ephemeral, requirePerm } = require('../lib/utils');

// guildId -> Map(code -> { uses, inviterId })
const cache = new Map();

async function snapshot(guild) {
  const map = new Map();
  const invites = await guild.invites.fetch().catch(() => null);
  if (invites) for (const inv of invites.values()) map.set(inv.code, { uses: inv.uses ?? 0, inviterId: inv.inviterId });
  if (guild.vanityURLCode) {
    const vanity = await guild.fetchVanityData().catch(() => null);
    if (vanity) map.set(guild.vanityURLCode, { uses: vanity.uses, inviterId: 'vanity' });
  }
  return map;
}

const stats = (u) => ({ regular: 0, left: 0, fake: 0, bonus: 0, ...u });
const total = (u) => u.regular - u.left - u.fake + u.bonus;

const command = new SlashCommandBuilder()
  .setName('zaproszenia')
  .setDescription('Śledzenie zaproszeń')
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('sprawdz').setDescription('Ile osób ktoś zaprosił')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik (domyślnie Ty)')))
  .addSubcommand((s) => s.setName('ranking').setDescription('Top 10 zapraszających'))
  .addSubcommand((s) => s.setName('kanal').setDescription('[Admin] Kanał z informacją, kto kogo zaprosił')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (puste = wyłącz)').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('bonus').setDescription('[Admin] Dodaj/odejmij zaproszenia')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true))
    .addIntegerOption((o) => o.setName('ilosc').setDescription('Liczba (może być ujemna)').setRequired(true)))
  .addSubcommand((s) => s.setName('reset').setDescription('[Admin] Wyzeruj zaproszenia użytkownika')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true)));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).invites;
  const sub = interaction.options.getSubcommand();

  if (sub === 'sprawdz') {
    const user = interaction.options.getUser('uzytkownik') ?? interaction.user;
    const u = stats(cfg.users[user.id]);
    const by = cfg.joinedBy[user.id]?.by;
    return interaction.reply({ embeds: [embed().setAuthor({ name: user.tag, iconURL: user.displayAvatarURL() })
      .setTitle('📨 Zaproszenia')
      .setDescription(`**${total(u)}** zaproszeń\n✅ ${u.regular} dołączyło · ❌ ${u.left} wyszło · 🚫 ${u.fake} fałszywych · ➕ ${u.bonus} bonus`)
      .addFields({ name: 'Zaproszony przez', value: by === 'vanity' ? 'link niestandardowy' : by ? `<@${by}>` : 'nieznane' })] });
  }

  if (sub === 'ranking') {
    const top = Object.entries(cfg.users).map(([id, u]) => [id, total(stats(u))])
      .filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, 10);
    const medals = ['🥇', '🥈', '🥉'];
    return interaction.reply({ embeds: [embed().setTitle('🏆 Ranking zaproszeń').setDescription(
      top.map(([id, n], i) => `${medals[i] ?? `**${i + 1}.**`} <@${id}> – **${n}**`).join('\n') || 'Nikt jeszcze nikogo nie zaprosił.',
    )] });
  }

  if (!requirePerm(interaction)) return;
  if (sub === 'kanal') {
    cfg.channelId = interaction.options.getChannel('kanal')?.id ?? null;
    db.save();
    return ok(interaction, cfg.channelId ? `Informacje o zaproszeniach będą na <#${cfg.channelId}>.` : 'Wyłączono ogłaszanie zaproszeń.');
  }
  const user = interaction.options.getUser('uzytkownik');
  if (sub === 'bonus') {
    const u = (cfg.users[user.id] = stats(cfg.users[user.id]));
    u.bonus += interaction.options.getInteger('ilosc');
    db.save();
    return ok(interaction, `${user} ma teraz **${total(u)}** zaproszeń.`);
  }
  delete cfg.users[user.id];
  db.save();
  return ok(interaction, `Wyzerowano zaproszenia ${user}.`);
}

const events = {
  async [Events.InviteCreate](invite) {
    if (!invite.guild) return;
    const map = cache.get(invite.guild.id) ?? new Map();
    map.set(invite.code, { uses: invite.uses ?? 0, inviterId: invite.inviterId });
    cache.set(invite.guild.id, map);
  },
  async [Events.InviteDelete](invite) {
    cache.get(invite.guild?.id)?.delete(invite.code);
  },
  async [Events.GuildCreate](guild) {
    cache.set(guild.id, await snapshot(guild));
  },

  async [Events.GuildMemberAdd](member) {
    const { guild } = member;
    const before = cache.get(guild.id) ?? new Map();
    const after = await snapshot(guild);
    cache.set(guild.id, after);

    let inviterId = null; let code = null;
    for (const [c, info] of after) {
      if (info.uses > (before.get(c)?.uses ?? 0)) { inviterId = info.inviterId; code = c; break; }
    }
    // Zaproszenie jednorazowe znika po użyciu – jedyny brakujący kod to najpewniej ono.
    if (!inviterId) {
      const gone = [...before.keys()].filter((c) => !after.has(c));
      if (gone.length === 1) { code = gone[0]; inviterId = before.get(code).inviterId; }
    }

    const cfg = db.guild(guild.id).invites;
    if (inviterId) {
      // Konto młodsze niż 7 dni liczymy jako „fałszywe” zaproszenie.
      const fake = Date.now() - member.user.createdTimestamp < 7 * 86400e3;
      cfg.joinedBy[member.id] = { by: inviterId, fake };
      if (inviterId !== 'vanity') {
        const u = (cfg.users[inviterId] = stats(cfg.users[inviterId]));
        u.regular += 1;
        if (fake) u.fake += 1;
      }
      db.save();
    }

    if (!cfg.channelId) return;
    const channel = await guild.channels.fetch(cfg.channelId).catch(() => null);
    if (!channel?.isTextBased()) return;
    let text;
    if (!inviterId) text = `📥 ${member} dołączył, ale nie udało się ustalić, kto go zaprosił.`;
    else if (inviterId === 'vanity') text = `📥 ${member} dołączył przez link niestandardowy serwera.`;
    else text = `📥 ${member} dołączył, zaproszony przez <@${inviterId}> (\`${code}\`), który ma teraz **${total(stats(cfg.users[inviterId]))}** zaproszeń.`;
    await channel.send({ embeds: [embed(COLORS.success).setDescription(text)], allowedMentions: { users: [member.id] } });
  },

  async [Events.GuildMemberRemove](member) {
    const cfg = db.guild(member.guild.id).invites;
    const entry = cfg.joinedBy[member.id];
    delete cfg.joinedBy[member.id];
    if (!entry || entry.by === 'vanity') { db.save(); return; }
    const u = (cfg.users[entry.by] = stats(cfg.users[entry.by]));
    // Fałszywe zaproszenie już jest odjęte – nie odejmujemy go drugi raz jako „wyszło”.
    if (entry.fake) u.fake = Math.max(0, u.fake - 1);
    u.left += 1;
    db.save();
  },
};

async function init(client) {
  for (const guild of client.guilds.cache.values()) cache.set(guild.id, await snapshot(guild));
}

module.exports = { name: 'Zaproszenia', commands: [{ data: command, execute }], events, init };
