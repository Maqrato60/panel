'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ModalBuilder, TextInputBuilder, TextInputStyle, ActionRowBuilder, ButtonBuilder, ButtonStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, ok, fail, ephemeral } = require('../lib/utils');

const TEMPLATE = `**1.** Szanuj innych członków – zakaz obrażania, nękania i dyskryminacji.
**2.** Zakaz spamu, floodu i nadużywania wzmianek.
**3.** Zakaz reklamowania innych serwerów bez zgody administracji.
**4.** Zakaz treści NSFW, drastycznych i nielegalnych.
**5.** Pisz na kanałach zgodnie z ich przeznaczeniem.
**6.** Nie podszywaj się pod innych, w tym pod administrację.
**7.** Stosuj się do poleceń administracji i Regulaminu Discorda (discord.com/terms).

Nieznajomość regulaminu nie zwalnia z jego przestrzegania.`;

const rulesEmbed = (cfg) => embed().setTitle(cfg.title).setDescription(cfg.text || TEMPLATE);

const command = new SlashCommandBuilder()
  .setName('regulamin')
  .setDescription('Regulamin serwera')
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('pokaz').setDescription('Pokaż regulamin'))
  .addSubcommand((s) => s.setName('edytuj').setDescription('[Admin] Edytuj treść regulaminu'))
  .addSubcommand((s) => s.setName('wyslij').setDescription('[Admin] Opublikuj regulamin na kanale')
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText))
    .addRoleOption((o) => o.setName('rola_po_akceptacji').setDescription('Dodaj przycisk „Akceptuję”, który daje tę rolę')));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).rules;
  const sub = interaction.options.getSubcommand();
  if (sub === 'pokaz') return ephemeral(interaction, { embeds: [rulesEmbed(cfg)] });

  if (!interaction.memberPermissions.has(PermissionFlagsBits.ManageGuild)) return fail(interaction, 'Nie masz uprawnień do tej komendy.');

  if (sub === 'edytuj') {
    const modal = new ModalBuilder().setCustomId('rules:save').setTitle('Regulamin serwera').addComponents(
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('title').setLabel('Tytuł')
        .setStyle(TextInputStyle.Short).setMaxLength(256).setRequired(true).setValue(cfg.title)),
      new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('text').setLabel('Treść regulaminu')
        .setStyle(TextInputStyle.Paragraph).setMaxLength(4000).setRequired(true).setValue(cfg.text || TEMPLATE)),
    );
    return interaction.showModal(modal);
  }

  const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
  const role = interaction.options.getRole('rola_po_akceptacji');
  if (role && (role.managed || role.position >= interaction.guild.members.me.roles.highest.position)) {
    return fail(interaction, 'Nie mogę nadawać tej roli – przenieś rolę bota wyżej.');
  }
  cfg.roleId = role?.id ?? null;
  db.save();
  const components = role ? [new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('rules:accept').setLabel('Akceptuję regulamin').setEmoji('✅').setStyle(ButtonStyle.Success),
  )] : [];
  await channel.send({ embeds: [rulesEmbed(cfg)], components });
  return ok(interaction, `Regulamin opublikowany na ${channel}.${cfg.text ? '' : ' (użyto szablonu – zmień go przez `/regulamin edytuj`)'}`);
}

const components = {
  async rules(interaction, [action]) {
    const cfg = db.guild(interaction.guildId).rules;
    if (action === 'save') {
      cfg.title = interaction.fields.getTextInputValue('title');
      cfg.text = interaction.fields.getTextInputValue('text');
      db.save();
      return ok(interaction, 'Zapisano regulamin. Opublikuj go: `/regulamin wyslij`.');
    }
    if (action === 'accept') {
      if (!cfg.roleId || !interaction.guild.roles.cache.has(cfg.roleId)) return fail(interaction, 'Rola za akceptację nie jest skonfigurowana.');
      if (interaction.member.roles.cache.has(cfg.roleId)) return ok(interaction, 'Regulamin został już przez Ciebie zaakceptowany.');
      await interaction.member.roles.add(cfg.roleId, 'Akceptacja regulaminu');
      return ok(interaction, 'Dziękujemy za akceptację regulaminu!');
    }
  },
};

module.exports = { name: 'Regulamin', commands: [{ data: command, execute }], components };
