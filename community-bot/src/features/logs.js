'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType, Events } = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, sendLog, ts } = require('../lib/utils');

const cut = (s, n = 1000) => (s && s.length > n ? `${s.slice(0, n)}…` : s) || '—';

const command = new SlashCommandBuilder()
  .setName('logi')
  .setDescription('Kanał logów serwera')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('kanal').setDescription('Ustaw kanał logów')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText).setRequired(true)))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz logi'));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).logs;
  if (interaction.options.getSubcommand() === 'kanal') {
    cfg.channelId = interaction.options.getChannel('kanal').id;
    db.save();
    return ok(interaction, `Logi będą wysyłane na <#${cfg.channelId}>.`);
  }
  cfg.channelId = null;
  db.save();
  return ok(interaction, 'Logi wyłączone.');
}

const isLogChannel = (channel) => channel?.guild && db.guild(channel.guild.id).logs.channelId === channel.id;

const events = {
  async [Events.MessageDelete](msg) {
    if (!msg.guild || msg.author?.bot || isLogChannel(msg.channel)) return;
    if (msg.partial && !msg.content) {
      return sendLog(msg.guild, embed(COLORS.error).setTitle('🗑️ Usunięto wiadomość').setDescription(`Kanał: ${msg.channel} (treść niedostępna – wiadomość sprzed uruchomienia bota)`));
    }
    const e = embed(COLORS.error).setTitle('🗑️ Usunięto wiadomość').addFields(
      { name: 'Autor', value: `${msg.author} (${msg.author.tag})`, inline: true },
      { name: 'Kanał', value: `${msg.channel}`, inline: true },
      { name: 'Treść', value: cut(msg.content) },
    );
    if (msg.attachments.size) e.addFields({ name: 'Załączniki', value: msg.attachments.map((a) => a.name).join(', ') });
    return sendLog(msg.guild, e);
  },

  async [Events.MessageBulkDelete](messages, channel) {
    if (isLogChannel(channel)) return;
    return sendLog(channel.guild, embed(COLORS.error).setTitle('🗑️ Masowe usunięcie').setDescription(`Usunięto **${messages.size}** wiadomości na ${channel}.`));
  },

  async [Events.MessageUpdate](oldMsg, newMsg) {
    if (!newMsg.guild || newMsg.author?.bot || isLogChannel(newMsg.channel)) return;
    if (oldMsg.partial || oldMsg.content === newMsg.content) return;
    return sendLog(newMsg.guild, embed(COLORS.warn).setTitle('✏️ Edytowano wiadomość').setURL(newMsg.url).addFields(
      { name: 'Autor', value: `${newMsg.author} (${newMsg.author.tag})`, inline: true },
      { name: 'Kanał', value: `${newMsg.channel}`, inline: true },
      { name: 'Przed', value: cut(oldMsg.content) },
      { name: 'Po', value: cut(newMsg.content) },
    ));
  },

  async [Events.GuildMemberAdd](member) {
    return sendLog(member.guild, embed(COLORS.success).setTitle('📥 Dołączył użytkownik').setThumbnail(member.user.displayAvatarURL())
      .setDescription(`${member} (${member.user.tag})`)
      .addFields({ name: 'Konto utworzone', value: ts(member.user.createdAt, 'R'), inline: true },
        { name: 'Liczba członków', value: String(member.guild.memberCount), inline: true }));
  },

  async [Events.GuildMemberRemove](member) {
    const roles = member.roles?.cache.filter((r) => r.id !== member.guild.id).map((r) => `${r}`).join(' ') || '—';
    return sendLog(member.guild, embed(COLORS.error).setTitle('📤 Wyszedł użytkownik').setThumbnail(member.user.displayAvatarURL())
      .setDescription(`${member.user} (${member.user.tag})`)
      .addFields({ name: 'Role', value: cut(roles) }));
  },

  async [Events.GuildMemberUpdate](oldM, newM) {
    if (oldM.partial) return;
    const added = newM.roles.cache.filter((r) => !oldM.roles.cache.has(r.id));
    const removed = oldM.roles.cache.filter((r) => !newM.roles.cache.has(r.id));
    if (added.size || removed.size) {
      const e = embed(COLORS.info).setTitle('🎭 Zmiana ról').setDescription(`${newM} (${newM.user.tag})`);
      if (added.size) e.addFields({ name: 'Dodane', value: added.map((r) => `${r}`).join(' ') });
      if (removed.size) e.addFields({ name: 'Usunięte', value: removed.map((r) => `${r}`).join(' ') });
      await sendLog(newM.guild, e);
    }
    if (oldM.nickname !== newM.nickname) {
      await sendLog(newM.guild, embed(COLORS.info).setTitle('🏷️ Zmiana pseudonimu').setDescription(`${newM}`).addFields(
        { name: 'Przed', value: oldM.nickname ?? '—', inline: true }, { name: 'Po', value: newM.nickname ?? '—', inline: true }));
    }
  },

  async [Events.ChannelCreate](channel) {
    if (channel.guild) return sendLog(channel.guild, embed(COLORS.success).setTitle('➕ Utworzono kanał').setDescription(`${channel} (\`${channel.name}\`)`));
  },
  async [Events.ChannelDelete](channel) {
    if (channel.guild) return sendLog(channel.guild, embed(COLORS.error).setTitle('➖ Usunięto kanał').setDescription(`\`#${channel.name}\``));
  },
  async [Events.GuildRoleCreate](role) {
    return sendLog(role.guild, embed(COLORS.success).setTitle('➕ Utworzono rolę').setDescription(`${role} (\`${role.name}\`)`));
  },
  async [Events.GuildRoleDelete](role) {
    return sendLog(role.guild, embed(COLORS.error).setTitle('➖ Usunięto rolę').setDescription(`\`${role.name}\``));
  },

  async [Events.VoiceStateUpdate](oldS, newS) {
    const member = newS.member ?? oldS.member;
    if (!member || member.user.bot || oldS.channelId === newS.channelId) return;
    let text;
    if (!oldS.channelId) text = `🔊 ${member} dołączył do ${newS.channel}`;
    else if (!newS.channelId) text = `🔇 ${member} opuścił ${oldS.channel}`;
    else text = `🔀 ${member} przeszedł z ${oldS.channel} do ${newS.channel}`;
    return sendLog(member.guild, embed(COLORS.muted).setDescription(text));
  },
};

module.exports = { name: 'Logi', commands: [{ data: command, execute }], events };
