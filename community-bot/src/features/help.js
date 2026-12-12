'use strict';
const { SlashCommandBuilder, InteractionContextType } = require('discord.js');
const { embed, ephemeral } = require('../lib/utils');

const SECTIONS = [
  ['🎫 Tickety i obsługa', '`/tickety` – panel, konfiguracja, zamknij, dodaj/usuń osobę\n`/transkrypt` – transkrypt HTML kanału\n`/propozycja` – zgłoś propozycję · `/propozycje` – konfiguracja'],
  ['🚫 Moderacja i bezpieczeństwo', '`/weryfikacja panel`\n`/ban` `/unban` `/kick` `/wycisz` `/odcisz` `/ostrzez` `/ostrzezenia` `/usun-ostrzezenie` `/wyczysc` `/slowmode` `/zablokuj` `/odblokuj`\n`/antylink` · `/antyreklama` · `/logi`'],
  ['👋 Powitania i role', '`/powitania` – kanał, wiadomość, autorola\n`/pozegnania`\n`/reactionrole` – panel, dodaj, usuń, lista'],
  ['🎉 Zaangażowanie społeczności', '`/konkurs` – start, zakończ, reroll\n`/ankieta` – utwórz, zakończ\n`/zaproszenia` – sprawdź, ranking\n`/boosty` – podziękowania za boost'],
  ['🎮 Rozrywka i aktywność', '`/poziom` · `/ranking` · `/poziomy` (konfiguracja)\n`/ostatnia-litera` · `/liczenie`\n`/kanaly-glosowe` · `/glosowy` – Twój prywatny kanał'],
  ['📊 Statystyki', '`/statystyki serwer` · `/statystyki kanaly`'],
  ['⚙️ Wygląd i automatyzacja', '`/embed` – wyślij, edytuj\n`/regulamin` – pokaż, edytuj, wyślij\n`/autoodpowiedzi` – dodaj, usuń, lista'],
  ['🔐 Uprawnienia', '`/permisje zezwol|zablokuj|usun|reset|lista` – które role mogą używać których komend (tylko administrator)'],
];

const command = new SlashCommandBuilder()
  .setName('pomoc')
  .setDescription('Lista funkcji i komend bota')
  .setContexts(InteractionContextType.Guild);

async function execute(interaction) {
  const e = embed()
    .setTitle('📚 Pakiet Community Max – pomoc')
    .setDescription('Łącznie **23 funkcje**. Komendy konfiguracyjne widzą tylko osoby z odpowiednimi uprawnieniami.')
    .addFields(SECTIONS.map(([name, value]) => ({ name, value })))
    .setThumbnail(interaction.client.user.displayAvatarURL());
  return ephemeral(interaction, { embeds: [e] });
}

module.exports = { name: 'Pomoc', commands: [{ data: command, execute }] };
