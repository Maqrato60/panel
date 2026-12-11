'use strict';
const {
  SlashCommandBuilder, PermissionFlagsBits, ChannelType, InteractionContextType,
  ActionRowBuilder, ButtonBuilder, ButtonStyle,
} = require('discord.js');
const db = require('../lib/db');
const { embed, COLORS, ok, fail, ephemeral, parseDuration, ts, pickRandom } = require('../lib/utils');

function build(gw) {
  const ended = gw.ended;
  const e = embed(ended ? COLORS.muted : COLORS.primary)
    .setTitle(`🎉 ${gw.prize}`)
    .setDescription([
      gw.description ? `${gw.description}\n` : '',
      ended ? `Zakończono: ${ts(gw.endsAt, 'R')}` : `Koniec: ${ts(gw.endsAt, 'R')} (${ts(gw.endsAt)})`,
      `Organizator: <@${gw.hostId}>`,
      `Liczba zwycięzców: **${gw.winners}**`,
      `Uczestnicy: **${gw.entrants.length}**`,
      ended ? `\n🏆 Zwycięzcy: ${gw.winnerIds.length ? gw.winnerIds.map((id) => `<@${id}>`).join(', ') : 'brak (za mało uczestników)'}` : '',
    ].filter(Boolean).join('\n'))
    .setFooter({ text: ended ? 'Konkurs zakończony' : 'Kliknij przycisk, aby wziąć udział!' });
  const row = new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId('giveaway:join').setEmoji('🎉').setLabel(ended ? 'Zakończony' : 'Weź udział')
      .setStyle(ended ? ButtonStyle.Secondary : ButtonStyle.Primary).setDisabled(ended),
  );
  return { embeds: [e], components: [row] };
}

async function finish(client, guildId, messageId, reroll = false) {
  const gw = db.guild(guildId).giveaways[messageId];
  if (!gw) return null;
  gw.ended = true;
  gw.winnerIds = pickRandom(gw.entrants, gw.winners);
  db.save();
  const guild = client.guilds.cache.get(guildId);
  const channel = guild && await guild.channels.fetch(gw.channelId).catch(() => null);
  if (!channel) return gw;
  const msg = await channel.messages.fetch(messageId).catch(() => null);
  if (msg) await msg.edit(build(gw)).catch(() => null);
  const text = gw.winnerIds.length
    ? `🎉 ${reroll ? 'Nowe losowanie! ' : ''}Gratulacje ${gw.winnerIds.map((id) => `<@${id}>`).join(', ')}! Wygrywacie **${gw.prize}**!`
    : `😢 Konkurs **${gw.prize}** zakończony – brak uczestników.`;
  await channel.send({ content: text, reply: msg ? { messageReference: msg.id } : undefined }).catch(() => null);
  return gw;
}

const command = new SlashCommandBuilder()
  .setName('konkurs')
  .setDescription('Konkursy (giveaway)')
  .setDefaultMemberPermissions(PermissionFlagsBits.ManageGuild)
  .setContexts(InteractionContextType.Guild)
  .addSubcommand((s) => s.setName('start').setDescription('Rozpocznij konkurs')
    .addStringOption((o) => o.setName('czas').setDescription('Czas trwania, np. 30m, 1d, 1w').setRequired(true))
    .addStringOption((o) => o.setName('nagroda').setDescription('Nagroda').setRequired(true).setMaxLength(200))
    .addIntegerOption((o) => o.setName('zwyciezcy').setDescription('Liczba zwycięzców (domyślnie 1)').setMinValue(1).setMaxValue(20))
    .addStringOption((o) => o.setName('opis').setDescription('Dodatkowy opis').setMaxLength(1000))
    .addChannelOption((o) => o.setName('kanal').setDescription('Kanał (domyślnie bieżący)').addChannelTypes(ChannelType.GuildText)))
  .addSubcommand((s) => s.setName('zakoncz').setDescription('Zakończ konkurs teraz')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości konkursu').setRequired(true)))
  .addSubcommand((s) => s.setName('reroll').setDescription('Wylosuj zwycięzców ponownie')
    .addStringOption((o) => o.setName('wiadomosc_id').setDescription('ID wiadomości konkursu').setRequired(true)))
  .addSubcommand((s) => s.setName('lista').setDescription('Aktywne konkursy'));

async function execute(interaction) {
  const all = db.guild(interaction.guildId).giveaways;
  const sub = interaction.options.getSubcommand();

  if (sub === 'start') {
    const ms = parseDuration(interaction.options.getString('czas'));
    if (!ms || ms < 10e3 || ms > 60 * 86400e3) return fail(interaction, 'Podaj czas od 10s do 60d, np. `1h`, `2d`, `1w`.');
    const channel = interaction.options.getChannel('kanal') ?? interaction.channel;
    const gw = {
      channelId: channel.id,
      prize: interaction.options.getString('nagroda'),
      description: interaction.options.getString('opis'),
      winners: interaction.options.getInteger('zwyciezcy') ?? 1,
      hostId: interaction.user.id,
      endsAt: Date.now() + ms,
      entrants: [], winnerIds: [], ended: false,
    };
    const msg = await channel.send(build(gw));
    all[msg.id] = gw;
    db.save();
    return ok(interaction, `Konkurs rozpoczęty na ${channel}! ID: \`${msg.id}\``);
  }

  if (sub === 'lista') {
    const active = Object.entries(all).filter(([, g]) => !g.ended);
    return ephemeral(interaction, { embeds: [embed(COLORS.info).setTitle('🎉 Aktywne konkursy').setDescription(
      active.map(([id, g]) => `**${g.prize}** · <#${g.channelId}> · koniec ${ts(g.endsAt, 'R')} · \`${id}\` · ${g.entrants.length} uczestn.`).join('\n') || 'Brak aktywnych konkursów.',
    )] });
  }

  const id = interaction.options.getString('wiadomosc_id').trim();
  const gw = all[id];
  if (!gw) return fail(interaction, 'Nie znaleziono konkursu o tym ID.');
  if (sub === 'zakoncz') {
    if (gw.ended) return fail(interaction, 'Ten konkurs już się zakończył.');
    await finish(interaction.client, interaction.guildId, id);
    return ok(interaction, 'Konkurs zakończony.');
  }
  if (!gw.ended) return fail(interaction, 'Konkurs jeszcze trwa – użyj `/konkurs zakoncz`.');
  await finish(interaction.client, interaction.guildId, id, true);
  return ok(interaction, 'Wylosowano ponownie.');
}

const components = {
  async giveaway(interaction) {
    const gw = db.guild(interaction.guildId).giveaways[interaction.message.id];
    if (!gw || gw.ended) return fail(interaction, 'Ten konkurs już się zakończył.');
    const idx = gw.entrants.indexOf(interaction.user.id);
    if (idx === -1) gw.entrants.push(interaction.user.id); else gw.entrants.splice(idx, 1);
    db.save();
    await interaction.update(build(gw));
    return ephemeral(interaction, idx === -1 ? '🎉 Bierzesz udział w konkursie. Powodzenia!' : '👋 Wycofano Twój udział.');
  },
};

function init(client) {
  // Sprawdzanie zakończonych konkursów (działa też po restarcie bota).
  setInterval(() => {
    const now = Date.now();
    for (const guildId of db.allGuildIds()) {
      if (!client.guilds.cache.has(guildId)) continue;
      const all = db.guild(guildId).giveaways;
      for (const [id, gw] of Object.entries(all)) {
        if (!gw.ended && gw.endsAt <= now) finish(client, guildId, id).catch((e) => console.error('[konkursy]', e));
        // Sprzątanie: zakończone ponad 30 dni temu.
        if (gw.ended && gw.endsAt < now - 30 * 86400e3) { delete all[id]; db.save(); }
      }
    }
  }, 10e3);
}

module.exports = { name: 'Konkursy', commands: [{ data: command, execute }], components, init };
