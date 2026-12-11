'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ModalBuilder, TextInputBuilder, TextInputStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, sendLog } = require('../lib/utils');

// Oczekujące captcha: userId -> { answer, expires }. Odpowiedź nie trafia do klienta.
const pending = new Map();

const command = new SlashCommandBuilder()
  .setName('weryfikacja')
  .setDescription('System weryfikacji nowych członków')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('panel').setDescription('Wyślij panel weryfikacji')
    .addRoleOption((o) => o.setName('rola').setDescription('Rola nadawana po weryfikacji').setRequired(true))
    .addStringOption((o) => o.setName('tryb').setDescription('Sposób weryfikacji').addChoices(
      { name: 'Przycisk', value: 'button' },
      { name: 'Captcha (zadanie matematyczne)', value: 'captcha' },
    ))
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText))
    .addStringOption((o) => o.setName('opis').setDescription('Własny opis panelu').setMaxLength(2000)));

async function execute(interaction) {
  const cfg = db.guild(interaction.guildId).verification;
  const role = interaction.options.getRole('rola');
  const me = interaction.guild.members.me;
  if (role.managed || role.position >= me.roles.highest.position) {
    return fail(interaction, 'Nie mogę nadawać tej roli – przenieś rolę bota wyżej niż ta rola.');
  }
  cfg.roleId = role.id;
  cfg.mode = interaction.options.getString('tryb') ?? 'button';
  db.save();
  const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
  const e = embed()
    .setTitle('🛡️ Weryfikacja')
    .setDescription(interaction.options.getString('opis')
      ?? `Aby uzyskać dostęp do serwera, kliknij przycisk poniżej${cfg.mode === 'captcha' ? ' i rozwiąż krótkie zadanie' : ''}.`);
  const row = new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('verify:start').setLabel('Zweryfikuj się').setEmoji('✅').setStyle(ButtonStyle.Success),
  );
  await channel.send({ embeds: [e], components: [row] });
  return ok(interaction, `Panel weryfikacji wysłany na ${channel}. Rola: ${role}, tryb: ${cfg.mode === 'captcha' ? 'captcha' : 'przycisk'}.`);
}

async function grant(interaction) {
  const cfg = db.guild(interaction.guildId).verification;
  await interaction.member.roles.add(cfg.roleId, 'Weryfikacja');
  await sendLog(interaction.guild, embed(COLORS.success).setTitle('🛡️ Weryfikacja')
    .setDescription(`${interaction.user} (${interaction.user.tag}) przeszedł weryfikację.`));
  return ok(interaction, 'Zweryfikowano! Miłego pobytu na serwerze. 🎉');
}

const components = {
  async verify(interaction, [action]) {
    const cfg = db.guild(interaction.guildId).verification;
    if (!cfg.roleId || !interaction.guild.roles.cache.has(cfg.roleId)) return fail(interaction, 'Weryfikacja nie jest poprawnie skonfigurowana.');
    if (interaction.member.roles.cache.has(cfg.roleId)) return fail(interaction, 'Jesteś już zweryfikowany.');

    if (action === 'start') {
      if (cfg.mode !== 'captcha') return grant(interaction);
      const a = 2 + Math.floor(Math.random() * 18);
      const b = 2 + Math.floor(Math.random() * 18);
      pending.set(interaction.user.id, { answer: a + b, expires: Date.now() + 5 * 60e3 });
      const modal = new ModalBuilder().setCustomId('verify:answer').setTitle('Weryfikacja').addComponents(
        new ActionRowBuilder().addComponents(new TextInputBuilder().setCustomId('answer')
          .setLabel(`Ile to ${a} + ${b}?`).setStyle(TextInputStyle.Short).setMaxLength(4).setRequired(true)),
      );
      return interaction.showModal(modal);
    }

    if (action === 'answer') {
      const p = pending.get(interaction.user.id);
      pending.delete(interaction.user.id);
      if (!p || p.expires < Date.now()) return fail(interaction, 'Zadanie wygasło. Kliknij przycisk ponownie.');
      if (Number(interaction.fields.getTextInputValue('answer').trim()) !== p.answer) {
        return fail(interaction, 'Zła odpowiedź. Kliknij przycisk i spróbuj ponownie.');
      }
      return grant(interaction);
    }
  },
};

module.exports = { name: 'Weryfikacja', commands: [{ data: command, execute }], components };
