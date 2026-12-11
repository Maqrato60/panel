'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, requirePerm, sendLog, ts } = require('../lib/utils');
const { createTranscript } = require('../lib/transcript');

const TICKET_PERMS = [
  PermissionFlagsBits.ViewChannel, PermissionFlagsBits.SendMessages,
  PermissionFlagsBits.ReadMessageHistory, PermissionFlagsBits.AttachFiles, PermissionFlagsBits.EmbedLinks,
];

const isStaff = (member, cfg) => member.permissions.has(PermissionFlagsBits.ManageChannels)
  || (cfg.staffRoleId && member.roles.cache.has(cfg.staffRoleId));

async function openTicket(interaction, reason) {
  const { guild, user } = interaction;
  const g = db.guild(guild.id);
  const cfg = g.tickets;

  const existing = Object.entries(cfg.open).find(([, t]) => t.userId === user.id);
  if (existing && guild.channels.cache.has(existing[0])) {
    return fail(interaction, `Masz już otwarty ticket: <#${existing[0]}>`);
  }
  if (existing) delete cfg.open[existing[0]];

  await interaction.deferReply({ flags: 64 });
  cfg.counter += 1;
  const number = cfg.counter;
  const overwrites = [
    { id: guild.roles.everyone.id, deny: [PermissionFlagsBits.ViewChannel] },
    { id: user.id, allow: TICKET_PERMS },
    { id: interaction.client.user.id, allow: [...TICKET_PERMS, PermissionFlagsBits.ManageChannels] },
  ];
  if (cfg.staffRoleId) overwrites.push({ id: cfg.staffRoleId, allow: [...TICKET_PERMS, PermissionFlagsBits.ManageMessages] });

  const channel = await guild.channels.create({
    name: `ticket-${String(number).padStart(4, '0')}`,
    type: ChannelType.GuildText,
    parent: cfg.categoryId && guild.channels.cache.has(cfg.categoryId) ? cfg.categoryId : null,
    topic: `Ticket #${number} · ${user.tag} (${user.id})`,
    permissionOverwrites: overwrites,
  });
  cfg.open[channel.id] = { userId: user.id, number, createdAt: Date.now(), claimedBy: null, reason };
  db.save();

  const e = embed()
    .setTitle(`🎫 Ticket #${number}`)
    .setDescription(`Witaj ${user}! Opisz dokładnie swój problem – obsługa odpowie najszybciej, jak to możliwe.`)
    .addFields({ name: 'Powód', value: reason || 'Nie podano' });
  const row = new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('ticket:close').setLabel('Zamknij').setEmoji('🔒').setStyle(ButtonStyle.Danger),
    new ButtonBuilder().setCustomId('ticket:claim').setLabel('Przejmij').setEmoji('🙋').setStyle(ButtonStyle.Secondary),
  );
  await channel.send({
    content: `${user}${cfg.staffRoleId ? ` <@&${cfg.staffRoleId}>` : ''}`,
    embeds: [e], components: [row],
  });
  await interaction.editReply({ content: `✅ Utworzono ticket: ${channel}` });
  await sendLog(guild, embed(COLORS.info).setTitle('🎫 Otwarto ticket')
    .setDescription(`${channel} · ${user} (${user.tag})`).addFields({ name: 'Powód', value: reason || 'Nie podano' }));
}

async function closeTicket(interaction, reason = null) {
  const { guild, channel, user } = interaction;
  const cfg = db.guild(guild.id).tickets;
  const ticket = cfg.open[channel.id];
  if (!ticket) return fail(interaction, 'To nie jest kanał ticketu.');
  if (ticket.userId !== user.id && !isStaff(interaction.member, cfg)) {
    return fail(interaction, 'Tylko autor ticketu lub obsługa może go zamknąć.');
  }

  await interaction.reply({ embeds: [embed(COLORS.warn).setDescription('🔒 Ticket zostanie zamknięty za 5 sekund… Tworzę transkrypt.')] });
  const { attachment, count } = await createTranscript(channel);
  const info = embed(COLORS.error).setTitle(`🔒 Zamknięto ticket #${ticket.number}`).addFields(
    { name: 'Autor', value: `<@${ticket.userId}>`, inline: true },
    { name: 'Zamknął', value: `${user}`, inline: true },
    { name: 'Wiadomości', value: String(count), inline: true },
    { name: 'Otwarto', value: ts(ticket.createdAt), inline: true },
    { name: 'Przejął', value: ticket.claimedBy ? `<@${ticket.claimedBy}>` : '—', inline: true },
    { name: 'Powód zamknięcia', value: reason || 'Nie podano' },
  );

  const logId = cfg.logChannelId ?? db.guild(guild.id).logs.channelId;
  const logChannel = logId ? await guild.channels.fetch(logId).catch(() => null) : null;
  if (logChannel?.isTextBased()) await logChannel.send({ embeds: [info], files: [attachment] }).catch(() => null);
  const author = await interaction.client.users.fetch(ticket.userId).catch(() => null);
  if (author) await author.send({ embeds: [info.setFooter({ text: guild.name })], files: [attachment] }).catch(() => null);

  delete cfg.open[channel.id];
  db.save();
  setTimeout(() => channel.delete(`Ticket zamknięty przez ${user.tag}`).catch(() => null), 5000);
}

const command = new SlashCommandBuilder()
  .setName('tickety')
  .setDescription('System ticketów')
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('panel').setDescription('Wyślij panel do otwierania ticketów')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał panelu (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText))
    .addStringOption((o) => o.setName('tytul').setDescription('Tytuł panelu').setMaxLength(256))
    .addStringOption((o) => o.setName('opis').setDescription('Opis panelu').setMaxLength(2000)))
  .addSubcommand((s) => s.setName('konfiguracja').setDescription('Ustaw kategorię, rolę obsługi i kanał transkryptów')
    .addChannelOption((o) => o.setName('kategoria').setDescription('Kategoria dla ticketów').addChannelTypes(ChannelType.GuildCategory))
    .addRoleOption((o) => o.setName('rola_obslugi').setDescription('Rola, która widzi tickety'))
    .addChannelOption((o) => o.setName('kanal_transkryptow').setDescription('Kanał na transkrypty zamkniętych ticketów').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('zamknij').setDescription('Zamknij bieżący ticket')
    .addStringOption((o) => o.setName('powod').setDescription('Powód zamknięcia')))
  .addSubcommand((s) => s.setName('dodaj').setDescription('Dodaj osobę do bieżącego ticketu')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Kogo dodać').setRequired(true)))
  .addSubcommand((s) => s.setName('usun').setDescription('Usuń osobę z bieżącego ticketu')
    .addUserOption((o) => o.setName('uzytkownik').setDescription('Kogo usunąć').setRequired(true)));

async function execute(interaction) {
  const sub = interaction.options.getSubcommand();
  const cfg = db.guild(interaction.guildId).tickets;

  if (sub === 'panel') {
    if (!requirePerm(interaction)) return;
    const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
    const e = embed()
      .setTitle(interaction.options.getString('tytul') ?? '🎫 Centrum pomocy')
      .setDescription(interaction.options.getString('opis') ?? 'Potrzebujesz pomocy? Kliknij przycisk poniżej, aby otworzyć prywatny ticket z obsługą serwera.');
    const row = new ActionRowBuilder().addComponents(
      new ButtonBuilder().setCustomId('ticket:open').setLabel('Otwórz ticket').setEmoji('🎫').setStyle(ButtonStyle.Primary),
    );
    await channel.send({ embeds: [e], components: [row] });
    return ok(interaction, `Panel ticketów wysłany na ${channel}.`);
  }

  if (sub === 'konfiguracja') {
    if (!requirePerm(interaction)) return;
    const cat = interaction.options.getChannel('kategoria');
    const role = interaction.options.getRole('rola_obslugi');
    const log = interaction.options.getChannel('kanal_transkryptow');
    if (cat) cfg.categoryId = cat.id;
    if (role) cfg.staffRoleId = role.id;
    if (log) cfg.logChannelId = log.id;
    db.save();
    return ephemeral(interaction, { embeds: [embed(COLORS.success).setTitle('🎫 Konfiguracja ticketów').addFields(
      { name: 'Kategoria', value: cfg.categoryId ? `<#${cfg.categoryId}>` : 'brak (bez kategorii)', inline: true },
      { name: 'Rola obsługi', value: cfg.staffRoleId ? `<@&${cfg.staffRoleId}>` : 'brak', inline: true },
      { name: 'Transkrypty', value: cfg.logChannelId ? `<#${cfg.logChannelId}>` : 'kanał logów', inline: true },
    )] });
  }

  if (sub === 'zamknij') return closeTicket(interaction, interaction.options.getString('powod'));

  if (sub === 'dodaj' || sub === 'usun') {
    if (!cfg.open[interaction.channelId]) return fail(interaction, 'To nie jest kanał ticketu.');
    if (!isStaff(interaction.member, cfg)) return fail(interaction, 'Tylko obsługa może zarządzać osobami w tickecie.');
    const user = interaction.options.getUser('uzytkownik');
    if (sub === 'dodaj') {
      await interaction.channel.permissionOverwrites.edit(user.id, { ViewChannel: true, SendMessages: true, ReadMessageHistory: true, AttachFiles: true });
      return interaction.reply({ embeds: [embed(COLORS.success).setDescription(`➕ Dodano ${user} do ticketu.`)] });
    }
    await interaction.channel.permissionOverwrites.delete(user.id);
    return interaction.reply({ embeds: [embed(COLORS.warn).setDescription(`➖ Usunięto ${user} z ticketu.`)] });
  }
}

const components = {
  async ticket(interaction, [action]) {
    if (action === 'open') {
      const modal = new ModalBuilder().setCustomId('ticket:modal').setTitle('Nowy ticket').addComponents(
        new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('reason').setLabel('W czym możemy pomóc?')
          .setStyle(TextInputStyle.Paragraph).setMaxLength(1000).setRequired(true)),
      );
      return interaction.showModal(modal);
    }
    if (action === 'modal') return openTicket(interaction, interaction.fields.getTextInputValue('reason'));
    if (action === 'close') return closeTicket(interaction);
    if (action === 'claim') {
      const cfg = db.guild(interaction.guildId).tickets;
      const ticket = cfg.open[interaction.channelId];
      if (!ticket) return fail(interaction, 'To nie jest kanał ticketu.');
      if (!isStaff(interaction.member, cfg)) return fail(interaction, 'Tylko obsługa może przejąć ticket.');
      if (ticket.claimedBy) return fail(interaction, `Ticket przejął już <@${ticket.claimedBy}>.`);
      ticket.claimedBy = interaction.user.id;
      db.save();
      return interaction.reply({ embeds: [embed(COLORS.info).setDescription(`🙋 ${interaction.user} przejął ten ticket i zajmie się Twoją sprawą.`)] });
    }
  },
};

const events = {
  // Ręcznie usunięty kanał ticketu nie blokuje użytkownikowi kolejnych.
  channelDelete(channel) {
    if (!channel.guild) return;
    const cfg = db.guild(channel.guild.id).tickets;
    if (cfg.open[channel.id]) { delete cfg.open[channel.id]; db.save(); }
  },
};

module.exports = { name: 'Tickety', commands: [{ data: command, execute }], components, events, closeTicket };
