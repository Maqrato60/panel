'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ModalBuilder, TextInputBuilder, TextInputStyle, ActionRowBuilder, EmbedBuilder,
} = require('discord.js');
const { ok, fail, COLORS } = require('../lib/utils');

const field = (id, label, style, { required = false, max = 256, value } = {}) => {
  const input = new TextInputBuilder().setCustomId(id).setLabel(label).setStyle(style).setRequired(required).setMaxLength(max);
  if (value) input.setValue(value.slice(0, max));
  return new ActionRowBuilder().addComponents(input);
};

function modal(customId, title, e = null) {
  return new ModalBuilder().setCustomId(customId).setTitle(title).addComponents(
    field('title', 'Tytuł', TextInputStyle.Short, { value: e?.title }),
    field('description', 'Treść', TextInputStyle.Paragraph, { required: true, max: 4000, value: e?.description }),
    field('color', 'Kolor (hex, np. #E91E63)', TextInputStyle.Short, { max: 7, value: e?.hexColor }),
    field('image', 'Link do obrazka (opcjonalnie)', TextInputStyle.Short, { max: 500, value: e?.image?.url }),
    field('footer', 'Stopka (opcjonalnie)', TextInputStyle.Short, { max: 2048, value: e?.footer?.text }),
  );
}

function buildEmbed(interaction) {
  const get = (id) => interaction.fields.getTextInputValue(id).trim();
  const e = new EmbedBuilder().setDescription(get('description'));
  const color = get('color');
  if (color && !/^#?[0-9a-f]{6}$/i.test(color)) throw new Error('Kolor musi być w formacie hex, np. #E91E63.');
  e.setColor(color ? parseInt(color.replace('#', ''), 16) : COLORS.primary);
  if (get('title')) e.setTitle(get('title'));
  const image = get('image');
  if (image) {
    if (!/^https?:\/\/\S+$/i.test(image)) throw new Error('Link do obrazka musi zaczynać się od http(s)://');
    e.setImage(image);
  }
  if (get('footer')) e.setFooter({ text: get('footer') });
  return e;
}

const command = new SlashCommandBuilder()
  .setName('embed')
  .setDescription('Twórz i edytuj embedy')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageMessages)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('wyslij').setDescription('Utwórz embed w formularzu')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText, ChannelType.GuildAnnouncement)))
  .addSubcommand((s) => s.setName('edytuj').setDescription('Edytuj embed wysłany przez bota')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości').setRequired(true))
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał wiadomości (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText, ChannelType.GuildAnnouncement)));

async function execute(interaction) {
  const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
  if (interaction.options.getSubcommand() === 'wyslij') {
    return interaction.showModal(modal(`embed:send:${channel.id}`, 'Nowy embed'));
  }
  const msg = await channel.messages.fetch(interaction.options.getString('wiadomosc_id').trim()).catch(() => null);
  if (!msg) return fail(interaction, 'Nie znalazłem tej wiadomości.');
  if (msg.author.id !== interaction.client.user.id) return fail(interaction, 'Mogę edytować tylko wiadomości wysłane przez siebie.');
  return interaction.showModal(modal(`embed:edit:${channel.id}:${msg.id}`, 'Edycja embeda', msg.embeds[0]));
}

const components = {
  async embed(interaction, [action, channelId, messageId]) {
    let e;
    try { e = buildEmbed(interaction); } catch (err) { return fail(interaction, err.message); }
    const channel = await interaction.guild.channels.fetch(channelId).catch(() => null);
    if (!channel) return fail(interaction, 'Kanał nie istnieje.');
    if (action === 'send') {
      await channel.send({ embeds: [e] });
      return ok(interaction, `Embed wysłany na ${channel}.`);
    }
    const msg = await channel.messages.fetch(messageId).catch(() => null);
    if (!msg) return fail(interaction, 'Wiadomość już nie istnieje.');
    await msg.edit({ embeds: [e] });
    return ok(interaction, 'Embed zaktualizowany.');
  },
};

module.exports = { name: 'Embedy', commands: [{ data: command, execute }], components };
