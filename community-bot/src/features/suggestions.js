'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, requirePerm } = require('../lib/utils');

const STATUS = {
  pending: { label: '⏳ Oczekuje', color: COLORS.primary },
  accepted: { label: '✅ Zaakceptowana', color: COLORS.success },
  rejected: { label: '❌ Odrzucona', color: COLORS.error },
};

function buildMessage(item, author) {
  const st = STATUS[item.status];
  const total = item.up.length + item.down.length;
  const pct = total ? Math.round((item.up.length / total) * 100) : 0;
  const e = embed(st.color)
    .setAuthor({ name: author?.tag ?? 'Użytkownik', iconURL: author?.displayAvatarURL() })
    .setTitle(`💡 Propozycja #${item.number}`)
    .setDescription(item.content)
    .addFields(
      { name: 'Głosy', value: `👍 **${item.up.length}** · 👎 **${item.down.length}** (${pct}% za)`, inline: true },
      { name: 'Status', value: st.label, inline: true },
    );
  if (item.response) e.addFields({ name: `Odpowiedź od ${item.responder ? `@${item.responder}` : 'administracji'}`, value: item.response });
  const done = item.status !== 'pending';
  const rows = [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('suggest:up').setEmoji('👍').setLabel(String(item.up.length)).setStyle(ButtonStyle.Success).setDisabled(done),
    new ButtonBuilder().setCustomId('suggest:down').setEmoji('👎').setLabel(String(item.down.length)).setStyle(ButtonStyle.Danger).setDisabled(done),
    new ButtonBuilder().setCustomId('suggest:review:accepted').setLabel('Akceptuj').setStyle(ButtonStyle.Secondary).setDisabled(done),
    new ButtonBuilder().setCustomId('suggest:review:rejected').setLabel('Odrzuć').setStyle(ButtonStyle.Secondary).setDisabled(done),
  )];
  return { embeds: [e], components: rows };
}

const userCmd = new SlashCommandBuilder()
  .setName('propozycja')
  .setDescription('Zgłoś propozycję dla serwera')
  .setContexts(InteractionContextType.Guild)
  .addStringOption((o) => o.setName('tresc').setDescription('Treść propozycji').setRequired(true).setMaxLength(2000));

const adminCmd = new SlashCommandBuilder()
  .setName('propozycje')
  .setDescription('Konfiguracja propozycji')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('kanal').setDescription('Ustaw kanał propozycji')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał').addChannelTypes(ChannelType.GuildText).setRequired(true)))
  .addSubcommand((s) => s.setName('wylacz').setDescription('Wyłącz propozycje'));

async function submit(interaction) {
  const g = db.guild(interaction.guildId).suggestions;
  if (!g.channelId) return fail(interaction, 'Propozycje nie są skonfigurowane. Administrator: `/propozycje kanal`.');
  const channel = await interaction.guild.channels.fetch(g.channelId).catch(() => null);
  if (!channel) return fail(interaction, 'Kanał propozycji nie istnieje.');
  g.counter += 1;
  const item = { number: g.counter, authorId: interaction.user.id, content: interaction.options.getString('tresc'), up: [], down: [], status: 'pending' };
  const msg = await channel.send(buildMessage(item, interaction.user));
  g.items[msg.id] = item;
  db.save();
  msg.startThread({ name: `Dyskusja – propozycja #${item.number}`, autoArchiveDuration: 10080 }).catch(() => null);
  return ok(interaction, `Twoja propozycja została wysłana: ${msg.url}`);
}

async function adminExecute(interaction) {
  const g = db.guild(interaction.guildId).suggestions;
  if (interaction.options.getSubcommand() === 'kanal') {
    g.channelId = interaction.options.getChannel('kanal').id;
    db.save();
    return ok(interaction, `Propozycje będą trafiać na <#${g.channelId}>. Użytkownicy zgłaszają je komendą \`/propozycja\`.`);
  }
  g.channelId = null;
  db.save();
  return ok(interaction, 'Propozycje wyłączone.');
}

const components = {
  async suggest(interaction, [action, status]) {
    const g = db.guild(interaction.guildId).suggestions;
    const item = g.items[interaction.message.id];
    if (!item) return fail(interaction, 'Nie znaleziono tej propozycji.');
    const author = await interaction.client.users.fetch(item.authorId).catch(() => null);

    if (action === 'up' || action === 'down') {
      if (item.status !== 'pending') return fail(interaction, 'Głosowanie zostało zakończone.');
      const uid = interaction.user.id;
      const [same, other] = action === 'up' ? [item.up, item.down] : [item.down, item.up];
      const otherIdx = other.indexOf(uid);
      if (otherIdx !== -1) other.splice(otherIdx, 1);
      const idx = same.indexOf(uid);
      if (idx === -1) same.push(uid); else same.splice(idx, 1);
      db.save();
      return interaction.update(buildMessage(item, author));
    }

    if (action === 'review') {
      if (!requirePerm(interaction)) return;
      const modal = new ModalBuilder()
        .setCustomId(`suggest:respond:${status}`)
        .setTitle(status === 'accepted' ? 'Akceptacja propozycji' : 'Odrzucenie propozycji')
        .addComponents(new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('response')
          .setLabel('Uzasadnienie (opcjonalnie)').setStyle(TextInputStyle.Paragraph).setRequired(false).setMaxLength(1000)));
      return interaction.showModal(modal);
    }

    if (action === 'respond') {
      if (!requirePerm(interaction)) return;
      item.status = status;
      item.response = interaction.fields.getTextInputValue('response') || null;
      item.responder = interaction.user.username;
      db.save();
      await interaction.update(buildMessage(item, author));
      if (author) {
        author.send({ embeds: [embed(STATUS[status].color).setDescription(
          `Twoja propozycja #${item.number} na **${interaction.guild.name}** ma status: **${STATUS[status].label}**\n${interaction.message.url}`,
        )] }).catch(() => null);
      }
    }
  },
};

module.exports = {
  name: 'Propozycje',
  commands: [{ data: userCmd, execute: submit }, { data: adminCmd, execute: adminExecute }],
  components,
};
