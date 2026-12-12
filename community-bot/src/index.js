'use strict';
require('dotenv').config();
const fs = require('node:fs');
const path = require('node:path');
const { Client, GatewayIntentBits, Partials, Events, ActivityType, Collection } = require('discord.js');
const db = require('./lib/db');
const { errEmbed, ephemeral } = require('./lib/utils');
const permissions = require('./features/permissions');

/**
 * Każdy plik w src/features eksportuje obiekt:
 *   name        – nazwa funkcji
 *   commands    – [{ data: SlashCommandBuilder, execute(interaction) }]
 *   components  – { prefiks: handler(interaction, args) } dla przycisków / menu / modali (customId "prefiks:arg1:arg2")
 *   events      – { [Events.X]: handler(...args) }
 *   init        – async (client) po zalogowaniu
 */
function loadFeatures() {
  const dir = path.join(__dirname, 'features');
  return fs.readdirSync(dir).filter((f) => f.endsWith('.js')).sort()
    .map((f) => require(path.join(dir, f)));
}

const features = loadFeatures();
const commands = new Collection();
const components = new Map();
const events = new Map();

for (const feature of features) {
  for (const cmd of feature.commands ?? []) {
    if (commands.has(cmd.data.name)) throw new Error(`Zduplikowana komenda /${cmd.data.name}`);
    // Uprawnienia sprawdza bot (features/permissions.js), żeby role nadane przez /permisje działały.
    // Domyślne uprawnienie komendy zapamiętujemy, a w Discordzie komenda jest widoczna dla wszystkich.
    const def = cmd.data.default_member_permissions;
    cmd.requiredPerm = def ? BigInt(def) : null;
    if (cmd.data.name !== 'permisje') cmd.data.setDefaultMemberPermissions(null);
    commands.set(cmd.data.name, cmd);
  }
  for (const [prefix, handler] of Object.entries(feature.components ?? {})) {
    if (components.has(prefix)) throw new Error(`Zduplikowany prefiks komponentu "${prefix}"`);
    components.set(prefix, handler);
  }
  for (const [event, handler] of Object.entries(feature.events ?? {})) {
    if (!events.has(event)) events.set(event, []);
    events.get(event).push({ feature: feature.name, handler });
  }
}

module.exports = { features, commands, components, events };

// Pozwala sprawdzić strukturę bez logowania (npm run check).
if (require.main !== module) return;

if (!process.env.DISCORD_TOKEN) {
  console.error('Brak DISCORD_TOKEN. Skopiuj .env.example do .env i wpisz token bota.');
  process.exit(1);
}

const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildMembers, // uprzywilejowany – włącz w Developer Portal
    GatewayIntentBits.GuildMessages,
    GatewayIntentBits.MessageContent, // uprzywilejowany – włącz w Developer Portal
    GatewayIntentBits.GuildMessageReactions,
    GatewayIntentBits.GuildVoiceStates,
    GatewayIntentBits.GuildInvites,
    GatewayIntentBits.GuildModeration,
  ],
  partials: [Partials.Message, Partials.Channel, Partials.Reaction, Partials.GuildMember, Partials.User],
  allowedMentions: { parse: ['users', 'roles'], repliedUser: false },
});

client.botCommands = commands;

for (const [event, handlers] of events) {
  client.on(event, (...args) => {
    for (const { feature, handler } of handlers) {
      Promise.resolve()
        .then(() => handler(...args))
        .catch((err) => console.error(`[${feature}] błąd w zdarzeniu ${event}:`, err));
    }
  });
}

client.on(Events.InteractionCreate, async (interaction) => {
  try {
    // Komenda z serwera, na którym bota nie ma jako członka (np. dodano go bez zakresu „bot”),
    // nie ma dostępu do kanałów ani ról – zamiast błędu podajemy link do poprawnego dodania.
    if (interaction.inGuild() && !interaction.inCachedGuild()) {
      if (interaction.isAutocomplete()) return interaction.respond([]);
      const invite = `https://discord.com/oauth2/authorize?client_id=${client.user.id}&permissions=8&scope=bot%20applications.commands`;
      return ephemeral(interaction, { embeds: [errEmbed(
        `Bota nie ma na tym serwerze jako członka, więc nie widzi kanałów ani ról.\nDodaj go tym linkiem (zakres **bot**): ${invite}`,
      )] });
    }
    if (interaction.inCachedGuild() && !interaction.channel) {
      await interaction.client.channels.fetch(interaction.channelId).catch(() => null);
    }
    if (interaction.isChatInputCommand()) {
      const cmd = commands.get(interaction.commandName);
      if (!cmd) return;
      const access = permissions.check(interaction, cmd);
      if (!access.allowed) return ephemeral(interaction, { embeds: [errEmbed(access.reason)] });
      interaction.botGranted = access.granted;
      await cmd.execute(interaction);
      return;
    }
    if (interaction.isAutocomplete()) {
      const cmd = commands.get(interaction.commandName);
      if (cmd?.autocomplete) await cmd.autocomplete(interaction);
      return;
    }
    if (interaction.isButton() || interaction.isAnySelectMenu() || interaction.isModalSubmit()) {
      const [prefix, ...args] = interaction.customId.split(':');
      const handler = components.get(prefix);
      if (handler) await handler(interaction, args);
    }
  } catch (err) {
    console.error('[interakcja] błąd:', err);
    if (interaction.isRepliable()) {
      await ephemeral(interaction, { embeds: [errEmbed('Wystąpił nieoczekiwany błąd. Spróbuj ponownie.')] }).catch(() => null);
    }
  }
});

client.once(Events.ClientReady, async () => {
  console.log(`✅ Zalogowano jako ${client.user.tag} (${client.guilds.cache.size} serwerów)`);
  client.user.setActivity('/pomoc', { type: ActivityType.Watching });

  const body = commands.map((c) => c.data.toJSON());
  try {
    if (process.env.GUILD_ID) {
      await client.application.commands.set(body, process.env.GUILD_ID);
      console.log(`📝 Zarejestrowano ${body.length} komend na serwerze ${process.env.GUILD_ID}`);
    } else {
      await client.application.commands.set(body);
      console.log(`📝 Zarejestrowano ${body.length} komend globalnie`);
    }
  } catch (err) {
    console.error('Nie udało się zarejestrować komend:', err);
  }

  for (const feature of features) {
    if (!feature.init) continue;
    try { await feature.init(client); } catch (err) { console.error(`[${feature.name}] błąd init:`, err); }
  }
});

function shutdown() {
  console.log('Zapisywanie danych i wyłączanie…');
  try { db.flush(); } catch (err) { console.error(err); }
  client.destroy().finally(() => process.exit(0));
}
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
process.on('unhandledRejection', (err) => console.error('Nieobsłużony błąd:', err));

client.login(process.env.DISCORD_TOKEN);
