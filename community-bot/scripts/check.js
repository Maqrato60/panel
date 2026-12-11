'use strict';
// Sprawdzenie bota bez łączenia z Discordem: ładowanie modułów, walidacja komend, testy logiki.
process.env.DATA_FILE = require('node:path').join(require('node:os').tmpdir(), `community-bot-check-${process.pid}.json`);
const assert = require('node:assert/strict');
const { features, commands, components } = require('../src/index');
const { parseDuration, fill, emojiKey } = require('../src/lib/utils');

let json;
try {
  json = commands.map((c) => c.data.toJSON());
} catch (err) {
  console.error('❌ Niepoprawna definicja komendy:', err);
  process.exit(1);
}

// Limity Discorda.
assert.ok(json.length <= 100, 'maks. 100 komend globalnych');
for (const c of json) {
  assert.match(c.name, /^[a-z0-9_-]{1,32}$/, `nazwa ${c.name}`);
  assert.ok(c.description.length <= 100, `opis ${c.name}`);
  assert.ok((c.options ?? []).length <= 25, `opcje ${c.name}`);
  for (const o of c.options ?? []) {
    assert.ok(o.description.length <= 100, `opis opcji ${c.name}.${o.name}`);
    for (const so of o.options ?? []) assert.ok(so.description.length <= 100, `opis opcji ${c.name}.${o.name}.${so.name}`);
    // Wymagane opcje muszą być przed opcjonalnymi.
    const req = (o.options ?? []).map((x) => !!x.required);
    assert.deepEqual(req, [...req].sort((a, b) => b - a), `kolejność opcji ${c.name} ${o.name}`);
  }
  const req = (c.options ?? []).filter((x) => x.type > 2).map((x) => !!x.required);
  assert.deepEqual(req, [...req].sort((a, b) => b - a), `kolejność opcji ${c.name}`);
  assert.ok(commands.get(c.name).execute, `brak execute dla ${c.name}`);
}

// Logika pomocnicza.
assert.equal(parseDuration('10m'), 600e3);
assert.equal(parseDuration('1h30m'), 5400e3);
assert.equal(parseDuration('2d'), 172800e3);
assert.equal(parseDuration('abc'), null);
assert.equal(parseDuration('10x'), null);
assert.equal(emojiKey('<:pepe:123456789>'), '123456789');
assert.equal(emojiKey(' 🎮 '), '🎮');
const fakeMember = { id: '1', displayName: 'Jan', user: { username: 'jan', tag: 'jan' }, guild: { name: 'Serwer', memberCount: 42 } };
assert.equal(fill('Hej {user}, {server} ma {memberCount} osób {nieznane}', fakeMember), 'Hej <@1>, Serwer ma 42 osób {nieznane}');

const { levelFromXp } = require('../src/features/levels');
assert.deepEqual(levelFromXp(0), { level: 0, current: 0, needed: 100 });
assert.equal(levelFromXp(100).level, 1);
assert.equal(levelFromXp(254).level, 1);
assert.equal(levelFromXp(255).level, 2);

console.log(`✅ Załadowano ${features.length} modułów, ${json.length} komend, ${components.size} typów komponentów.`);
for (const f of features) console.log(`   • ${f.name}: ${(f.commands ?? []).map((c) => `/${c.data.name}`).join(' ') || '—'}`);
