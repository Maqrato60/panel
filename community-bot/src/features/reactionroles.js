'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, emojiKey } = require('../lib/utils');

const command = new SlashCommandBuilder()
  .setName('reactionrole')
  .setDescription('Role za reakcje')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageRoles)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('panel').setDescription('Wyślij wiadomość-panel, do której dodasz role')
    .addStringOption((o) => o.setName('tytul').setDescription('Tytuł').setRequired(true).setMaxLength(256))
    .addStringOption((o) => o.setName('opis').setDescription('Opis (\\n = nowa linia)').setMaxLength(2000))
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('dodaj').setDescription('Przypisz rolę do reakcji na wiadomości')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości').setRequired(true))
    .addStringOption((o) => o.setName('emoji').setDescription('Emoji').setRequired(true))
    .addRoleOption((o) => o.setName('rola').setDescription('Rola').setRequired(true))
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał wiadomości (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('usun').setDescription('Usuń reakcję-rolę')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości').setRequired(true))
    .addStringOption((o) => o.setName('emoji').setDescription('Emoji').setRequired(true)))
  .addSubcommand((s) => s.setName('lista').setDescription('Lista reakcji-ról'));

async function execute(interaction) {
  const rr = db.guild(interaction.guildId).reactionRoles;
  const sub = interaction.options.getSubcommand();

  if (sub === 'panel') {
    const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
    const msg = await channel.send({ embeds: [embed()
      .setTitle(interaction.options.getString('tytul'))
      .setDescription((interaction.options.getString('opis') ?? 'Kliknij reakcję poniżej, aby otrzymać rolę. Kliknij ponownie, aby ją usunąć.').replace(/\\n/g, '\n'))] });
    return ok(interaction, `Panel wysłany. ID wiadomości: \`${msg.id}\`\nTeraz dodaj role: \`/reactionrole dodaj wiadomosc_id:${msg.id} emoji:🎮 rola:@Gracz\``);
  }

  if (sub === 'dodaj') {
    const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
    const msgId = interaction.options.getString('wiadomosc_id').trim();
    const emojiInput = interaction.options.getString('emoji').trim();
    const role = interaction.options.getRole('rola');
    if (role.managed || role.position >= interaction.guild.members.me.roles.highest.position) {
      return fail(interaction, 'Nie mogę nadawać tej roli – przenieś rolę bota wyżej.');
    }
    const msg = await channel.messages.fetch(msgId).catch(() => null);
    if (!msg) return fail(interaction, `Nie znalazłem wiadomości o tym ID na ${channel}.`);
    try { await msg.react(emojiInput); } catch { return fail(interaction, 'Nie mogę użyć tego emoji (musi być standardowe lub z tego serwera).'); }
    (rr[msg.id] ??= { channelId: channel.id, roles: {} }).roles[emojiKey(emojiInput)] = role.id;
    db.save();
    return ok(interaction, `Reakcja ${emojiInput} na [tej wiadomości](${msg.url}) daje rolę ${role}.`);
  }

  if (sub === 'usun') {
    const msgId = interaction.options.getString('wiadomosc_id').trim();
    const key = emojiKey(interaction.options.getString('emoji'));
    if (!rr[msgId]?.roles[key]) return fail(interaction, 'Nie ma takiej reakcji-roli.');
    delete rr[msgId].roles[key];
    if (!Object.keys(rr[msgId].roles).length) delete rr[msgId];
    db.save();
    return ok(interaction, 'Usunięto reakcję-rolę.');
  }

  const lines = Object.entries(rr).flatMap(([msgId, { channelId, roles }]) => Object.entries(roles).map(([key, roleId]) => {
    const emoji = /^\d+$/.test(key) ? `<:e:${key}>` : key;
    return `${emoji} → <@&${roleId}> · [wiadomość](https://discord.com/channels/${interaction.guildId}/${channelId}/${msgId})`;
  }));
  return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('🎭 Reaction Role').setDescription(lines.join('\n') || 'Brak skonfigurowanych reakcji-ról.')] });
}

async function handle(reaction, user, add) {
  if (user.bot) return;
  if (reaction.partial) reaction = await reaction.fetch().catch(() => null);
  if (!reaction?.message.guild) return;
  const entry = db.guild(reaction.message.guild.id).reactionRoles[reaction.message.id];
  const roleId = entry?.roles[reaction.emoji.id ?? reaction.emoji.name];
  if (!roleId) return;
  const member = await reaction.message.guild.members.fetch(user.id).catch(() => null);
  if (!member) return;
  if (add) await member.roles.add(roleId, 'Reaction Role').catch(() => null);
  else await member.roles.remove(roleId, 'Reaction Role').catch(() => null);
}

const events = {
  [Events.MessageReactionAdd]: (reaction, user) => handle(reaction, user, true),
  [Events.MessageReactionRemove]: (reaction, user) => handle(reaction, user, false),
};

module.exports = { name: 'Reaction Role', commands: [{ data: command, execute }], events };
