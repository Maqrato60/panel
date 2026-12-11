'use strict';
const { SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType } = require('discord.js');
const { embed, COLORS, fail } = require('../lib/utils');
const { createTranscript } = require('../lib/transcript');

const command = new SlashCommandBuilder()
  .setName('transkrypt')
  .setDescription('Wygeneruj transkrypt HTML kanału')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageMessages)
  .setContexts(InteractionContextType.Guild)
  .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)')
    .addChannelTypes(ChannelType.GuildText, ChannelType.PublicThread, ChannelType.PrivateThread));

async function execute(interaction) {
  const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
  if (!channel.permissionsFor(interaction.member).has(PermissionFlagsBits.ReadMessageHistory)) {
    return fail(interaction, 'Nie masz dostępu do historii tego kanału.');
  }
  await interaction.deferReply({ flags: 64 });
  const { attachment, count } = await createTranscript(channel);
  await interaction.editReply({
    embeds: [embed(COLORS.success).setDescription(`📄 Transkrypt kanału ${channel} – ${count} wiadomości.`)],
    files: [attachment],
  });
}

module.exports = { name: 'Transkrypty', commands: [{ data: command, execute }] };
