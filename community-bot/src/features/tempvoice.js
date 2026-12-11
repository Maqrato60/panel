'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { ok, fail } = require('../lib/utils');

const OWNER_PERMS = { ViewChannel: true, Connect: true, Speak: true, ManageChannels: true, MoveMembers: true, MuteMembers: true };

const adminCmd = new SlashCommandBuilder()
  .setName('kanaly-glosowe')
  .setDescription('Konfiguracja prywatnych kanałów głosowych')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('ustaw').setDescription('Kanał „Dołącz, aby utworzyć”')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał głosowy-generator').addChannelTypes(ChannelType.GuildVoice).setRequired(true))
    .addChannelOption((o) => o.setName('kategoria').setDescription('Gdzie tworzyć kanały (domyślnie kategoria generatora)').addChannelTypes(ChannelType.GuildCategory)))
  .addSubcommand((s) => s.setName('stworz').setDescription('Automatycznie utwórz kategorię i kanał-generator'))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz prywatne kanały'));

const ownerCmd = new SlashCommandBuilder()
  .setName('glosowy')
  .setDescription('Zarządzaj swoim prywatnym kanałem głosowym')
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('nazwa').setDescription('Zmień nazwę kanału')
    .addStringOption((o) => o.setName('nazwa').setDescription('Nowa nazwa').setRequired(true).setMaxLength(90)))
  .addSubcommand((s) => s.setName('limit').setDescription('Limit osób (0 = brak)')
    .addIntegerOption((o) => o.setName('liczba').setDescription('0–99').setMinValue(0).setMaxValue(99).setRequired(true)))
  .addSubcommand((s) => s.setName('zablokuj').setDescription('Tylko zaproszone osoby mogą dołączyć'))
  .addSubcommand((s) => s.setName('odblokuj').setDescription('Każdy może dołączyć'))
  .addSubcommand((s) => s.setName('ukryj').setDescription('Ukryj kanał przed innymi'))
  .addSubcommand((s) => s.setName('pokaz').setDescription('Pokaż kanał wszystkim'))
  .addSubcommand((s) => s.setName('zezwol').setDescription('Pozwól komuś dołączyć (także gdy zablokowany)')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true)))
  .addSubcommand((s) => s.setName('wyrzuc').setDescription('Wyrzuć i zablokuj użytkownika')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Użytkownik').setRequired(true)))
  .addSubcommand((s) => s.setName('przekaz').setDescription('Przekaż własność kanału')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Nowy właściciel').setRequired(true)))
  .addSubcommand((s) => s.setName('przejmij').setDescription('Przejmij kanał, jeśli właściciel wyszedł'));

async function adminExecute(interaction) {
  const cfg = db.guild(interaction.guildId).tempVoice;
  const sub = interaction.options.getSubcommand();
  if (sub === 'wylacz') { cfg.creatorChannelId = null; db.save(); return ok(interaction, 'Prywatne kanały wyłączone.'); }
  if (sub === 'stworz') {
    const category = await interaction.guild.channels.create({ name: '🔊 Prywatne kanały', type: ChannelType.GuildCategory });
    const creator = await interaction.guild.channels.create({ name: '➕ Stwórz kanał', type: ChannelType.GuildVoice, parent: category.id });
    cfg.creatorChannelId = creator.id;
    cfg.categoryId = category.id;
  } else {
    const creator = interaction.options.getChannel('kanal');
    cfg.creatorChannelId = creator.id;
    cfg.categoryId = interaction.options.getChannel('kategoria')?.id ?? creator.parentId ?? null;
  }
  db.save();
  return ok(interaction, `Gotowe! Dołącz do <#${cfg.creatorChannelId}>, aby utworzyć własny kanał. Zarządzanie: \`/glosowy\`.`);
}

async function ownerExecute(interaction) {
  const cfg = db.guild(interaction.guildId).tempVoice;
  const sub = interaction.options.getSubcommand();
  const channel = interaction.member.voice.channel;
  if (!channel || !cfg.channels[channel.id]) return fail(interaction, 'Musisz być na swoim prywatnym kanale głosowym.');
  const ownerId = cfg.channels[channel.id];

  if (sub === 'przejmij') {
    if (ownerId === interaction.user.id) return fail(interaction, 'To już Twój kanał.');
    if (channel.members.has(ownerId)) return fail(interaction, 'Właściciel nadal jest na kanale.');
    await channel.permissionOverwrites.delete(ownerId).catch(() => null);
    await channel.permissionOverwrites.edit(interaction.user.id, OWNER_PERMS);
    cfg.channels[channel.id] = interaction.user.id; db.save();
    return ok(interaction, 'Przejąłeś kanał.');
  }
  if (ownerId !== interaction.user.id) return fail(interaction, 'Tylko właściciel kanału może to zrobić.');

  const everyone = interaction.guild.roles.everyone;
  switch (sub) {
    case 'nazwa':
      await channel.setName(interaction.options.getString('nazwa'));
      return ok(interaction, 'Zmieniono nazwę kanału.');
    case 'limit': {
      const n = interaction.options.getInteger('liczba');
      await channel.setUserLimit(n);
      return ok(interaction, n ? `Limit: **${n}** osób.` : 'Usunięto limit osób.');
    }
    case 'zablokuj':
      await channel.permissionOverwrites.edit(everyone, { Connect: false });
      return ok(interaction, '🔒 Kanał zablokowany. Wpuść kogoś przez `/glosowy zezwol`.');
    case 'odblokuj':
      await channel.permissionOverwrites.edit(everyone, { Connect: null });
      return ok(interaction, '🔓 Kanał odblokowany.');
    case 'ukryj':
      await channel.permissionOverwrites.edit(everyone, { ViewChannel: false });
      return ok(interaction, '🙈 Kanał ukryty.');
    case 'pokaz':
      await channel.permissionOverwrites.edit(everyone, { ViewChannel: null });
      return ok(interaction, '👀 Kanał widoczny.');
    case 'zezwol': {
      const user = interaction.options.getUser('uzytkownik');
      await channel.permissionOverwrites.edit(user.id, { ViewChannel: true, Connect: true });
      return ok(interaction, `${user} może teraz dołączyć.`);
    }
    case 'wyrzuc': {
      const user = interaction.options.getUser('uzytkownik');
      if (user.id === interaction.user.id) return fail(interaction, 'Nie możesz wyrzucić siebie.');
      await channel.permissionOverwrites.edit(user.id, { Connect: false });
      const target = channel.members.get(user.id);
      if (target) await target.voice.disconnect('Wyrzucony z prywatnego kanału').catch(() => null);
      return ok(interaction, `${user} został wyrzucony i nie może wrócić.`);
    }
    case 'przekaz': {
      const user = interaction.options.getUser('uzytkownik');
      if (!channel.members.has(user.id)) return fail(interaction, 'Ta osoba musi być na kanale.');
      await channel.permissionOverwrites.delete(interaction.user.id).catch(() => null);
      await channel.permissionOverwrites.edit(user.id, OWNER_PERMS);
      cfg.channels[channel.id] = user.id; db.save();
      return ok(interaction, `Przekazano kanał ${user}.`);
    }
    default: return null;
  }
}

async function removeIfEmpty(channel, cfg) {
  if (channel && cfg.channels[channel.id] && channel.members.size === 0) {
    delete cfg.channels[channel.id];
    db.save();
    await channel.delete('Pusty prywatny kanał').catch(() => null);
  }
}

const events = {
  async [Events.VoiceStateUpdate](oldS, newS) {
    const guild = newS.guild;
    const cfg = db.guild(guild.id).tempVoice;

    if (oldS.channelId && oldS.channelId !== newS.channelId) await removeIfEmpty(oldS.channel, cfg);

    if (newS.channelId && newS.channelId === cfg.creatorChannelId && oldS.channelId !== newS.channelId) {
      const member = newS.member;
      // Ma już swój kanał? Przenieś go tam zamiast tworzyć kolejny.
      const existing = Object.entries(cfg.channels).find(([, owner]) => owner === member.id);
      if (existing && guild.channels.cache.has(existing[0])) return member.voice.setChannel(existing[0]).catch(() => null);

      const channel = await guild.channels.create({
        name: `🔊 ${member.displayName}`.slice(0, 100),
        type: ChannelType.GuildVoice,
        parent: cfg.categoryId && guild.channels.cache.has(cfg.categoryId) ? cfg.categoryId : newS.channel.parentId,
        permissionOverwrites: [{ id: member.id, allow: Object.keys(OWNER_PERMS).map((k) => PermissionFlagsBits[k]) }],
      });
      cfg.channels[channel.id] = member.id;
      db.save();
      await member.voice.setChannel(channel).catch(async () => {
        // Użytkownik zdążył wyjść – sprzątamy.
        delete cfg.channels[channel.id]; db.save();
        await channel.delete().catch(() => null);
      });
    }
  },
  async [Events.ChannelDelete](channel) {
    if (!channel.guild) return;
    const cfg = db.guild(channel.guild.id).tempVoice;
    if (cfg.channels[channel.id]) { delete cfg.channels[channel.id]; db.save(); }
  },
};

async function init(client) {
  // Sprzątanie kanałów, które opustoszały, gdy bot był wyłączony.
  for (const guild of client.guilds.cache.values()) {
    const cfg = db.guild(guild.id).tempVoice;
    for (const id of Object.keys(cfg.channels)) {
      const channel = guild.channels.cache.get(id);
      if (!channel) { delete cfg.channels[id]; db.save(); continue; }
      await removeIfEmpty(channel, cfg);
    }
  }
}

module.exports = {
  name: 'Prywatne Kanały Głosowe',
  commands: [{ data: adminCmd, execute: adminExecute }, { data: ownerCmd, execute: ownerExecute }],
  events,
  init,
};
