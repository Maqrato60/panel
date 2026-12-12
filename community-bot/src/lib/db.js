'use strict';
// Prosta, trwała baza danych w pliku JSON (zapis z opóźnieniem + atomowa podmiana pliku).
const fs = require('node:fs');
const path = require('node:path');

const FILE = path.resolve(process.env.DATA_FILE || path.join(__dirname, '..', '..', 'data', 'db.json'));

const DEFAULTS = () => ({
  tickets: { categoryId: null, staffRoleId: null, logChannelId: null, counter: 0, open: {} },
  suggestions: { channelId: null, counter: 0, items: {} },
  verification: { roleId: null, mode: 'button' },
  moderation: { warns: {} },
  antiLink: { enabled: false, whitelist: ['tenor.com', 'giphy.com'], exemptRoles: [] },
  antiAd: { enabled: false, exemptRoles: [] },
  logs: { channelId: null },
  welcome: { enabled: false, channelId: null, message: null, autoRoleId: null },
  goodbye: { enabled: false, channelId: null, message: null },
  reactionRoles: {},
  giveaways: {},
  polls: {},
  invites: { channelId: null, users: {}, joinedBy: {} },
  boosts: { enabled: false, channelId: null, message: null },
  levels: { enabled: true, channelId: null, rewards: {}, users: {} },
  lastLetter: { channelId: null, lastWord: null, lastUserId: null, used: [] },
  counting: { channelId: null, current: 0, lastUserId: null, lastMessageId: null, record: 0 },
  tempVoice: { creatorChannelId: null, categoryId: null, channels: {} },
  stats: { categoryId: null, channels: {} },
  rules: { title: '📜 Regulamin serwera', text: null, roleId: null },
  autoResponses: [],
  permissions: {},
});

let data = { guilds: {} };
let timer = null;

function load() {
  try {
    if (fs.existsSync(FILE)) data = JSON.parse(fs.readFileSync(FILE, 'utf8'));
    if (!data.guilds) data.guilds = {};
  } catch (err) {
    console.error(`[db] Nie udało się wczytać ${FILE}:`, err);
    // Zachowaj uszkodzony plik, żeby nie stracić danych.
    try { fs.copyFileSync(FILE, `${FILE}.broken-${Date.now()}`); } catch { /* ignore */ }
    data = { guilds: {} };
  }
}

function flush() {
  if (timer) { clearTimeout(timer); timer = null; }
  fs.mkdirSync(path.dirname(FILE), { recursive: true });
  const tmp = `${FILE}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data));
  fs.renameSync(tmp, FILE);
}

/** Zaplanuj zapis na dysk (łączy wiele zmian w jeden zapis). */
function save() {
  if (timer) return;
  timer = setTimeout(() => {
    timer = null;
    try { flush(); } catch (err) { console.error('[db] Błąd zapisu:', err); }
  }, 1000);
}

/** Zwraca (i tworzy w razie potrzeby) dane serwera, uzupełniając brakujące sekcje. */
function guild(id) {
  let g = data.guilds[id];
  if (!g) g = data.guilds[id] = {};
  const defs = DEFAULTS();
  for (const [key, value] of Object.entries(defs)) {
    if (g[key] === undefined) g[key] = value;
    else if (value && typeof value === 'object' && !Array.isArray(value)) {
      for (const [k, v] of Object.entries(value)) if (g[key][k] === undefined) g[key][k] = v;
    }
  }
  return g;
}

function allGuildIds() { return Object.keys(data.guilds); }

load();

module.exports = { guild, save, flush, allGuildIds, FILE };
