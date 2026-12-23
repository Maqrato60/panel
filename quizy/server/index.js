import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import http from 'node:http';
import { randomBytes, randomInt } from 'node:crypto';
import { extname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import qrcode from 'qrcode-generator';
import { WebSocketServer } from 'ws';
import { GameError, MODES, Room } from './game.js';
import { SAMPLES } from './samples.js';
import { InputError, Store } from './store.js';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const PUBLIC = join(ROOT, 'public');
const PORT = Number(process.env.PORT ?? 3100);
const HOST = process.env.HOST ?? '0.0.0.0';
const store = new Store(process.env.DATA_FILE ?? join(ROOT, 'data', 'bzik.json'));
const PAGES = new Set(['/', '/gra', '/host', '/nowa', '/quizy', '/edytor']);
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8' };
const MAX_ROOMS = 500;
const HOST_GONE_MS = 10 * 60_000;
const ROOM_MAX_MS = 4 * 3600_000;

const rooms = new Map(); // kod -> { room, hosts:Set<ws>, sockets:Map<playerId, ws>, hostSeen }

// --- pomocnicze ---

// Nagłówkowi proxy ufamy tylko wtedy, gdy łączy się z tej samej maszyny (nginx/Caddy).
function clientIp(req) {
  const ip = req.socket.remoteAddress ?? '';
  const local = ip === '127.0.0.1' || ip === '::1' || ip === '::ffff:127.0.0.1';
  const forwarded = req.headers['x-forwarded-for'];
  return local && forwarded ? forwarded.split(',').at(-1).trim() : ip;
}

function limiter(max, windowMs) {
  const hits = new Map();
  setInterval(() => { const t = Date.now(); for (const [k, h] of hits) if (h.until < t) hits.delete(k); }, windowMs).unref();
  return {
    blocked: (key) => { const h = hits.get(key); return !!h && h.until > Date.now() && h.n >= max; },
    hit(key) {
      const h = hits.get(key);
      if (!h || h.until <= Date.now()) hits.set(key, { n: 1, until: Date.now() + windowMs });
      else h.n++;
    },
    undo(key) { const h = hits.get(key); if (h?.n) h.n--; },
  };
}
const loginFails = limiter(10, 10 * 60_000);
const signups = limiter(10, 3600_000);
const signupTries = limiter(40, 3600_000);
const roomsMade = limiter(60, 3600_000);
const badCodes = limiter(40, 60_000);

function json(res, status, body, headers = {}) {
  res.writeHead(status, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', ...headers });
  res.end(JSON.stringify(body));
}

async function readBody(req) {
  // Wymóg JSON-a blokuje też formularze wysyłane z obcych stron.
  if (!req.headers['content-type']?.startsWith('application/json')) throw new InputError('Oczekiwano danych JSON.');
  const chunks = [];
  let size = 0;
  for await (const c of req) {
    size += c.length;
    if (size > 200_000) throw new InputError('Za dużo danych.');
    chunks.push(c);
  }
  try { return JSON.parse(Buffer.concat(chunks).toString('utf8')) ?? {}; } catch { throw new InputError('Niepoprawne dane.'); }
}

const sessionToken = (req) => /(?:^|;\s*)bzik=([0-9a-f]{64})/.exec(req.headers.cookie ?? '')?.[1];
const isHttps = (req) => req.headers['x-forwarded-proto'] === 'https';
const cookie = (req, value, age) => ({ 'set-cookie': `bzik=${value}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${age}${isHttps(req) ? '; Secure' : ''}` });
const summary = (q) => ({ id: q.id, title: q.title, count: q.questions.length });

// --- API ---

async function api(req, res, url) {
  const route = `${req.method} ${url.pathname}`;
  const token = sessionToken(req);
  const user = store.userBySession(token);
  const ip = clientIp(req);

  if (route === 'GET /api/start') {
    return json(res, 200, { login: user?.login ?? null, samples: SAMPLES.map(summary), quizzes: user ? store.quizzesOf(user).map(summary) : [] });
  }
  if (route === 'POST /api/konto') {
    const body = await readBody(req);
    if (signups.blocked(ip) || signupTries.blocked(ip)) return json(res, 429, { error: 'Za dużo nowych kont. Spróbuj za godzinę.' });
    // Liczymy przed haszowaniem, żeby równoległe żądania nie ominęły limitu.
    signupTries.hit(ip);
    signups.hit(ip);
    try {
      const s = await store.register(body.login, body.password);
      return json(res, 200, { login: s.user.login }, cookie(req, s.token, 30 * 86400));
    } catch (e) {
      signups.undo(ip);
      throw e;
    }
  }
  if (route === 'POST /api/logowanie') {
    const body = await readBody(req);
    if (loginFails.blocked(ip)) return json(res, 429, { error: 'Za dużo prób. Spróbuj za 10 minut.' });
    loginFails.hit(ip);
    const s = await store.login(body.login, body.password);
    loginFails.undo(ip);
    return json(res, 200, { login: s.user.login }, cookie(req, s.token, 30 * 86400));
  }
  if (route === 'POST /api/wylogowanie') {
    await readBody(req);
    store.logout(token);
    return json(res, 200, {}, cookie(req, '', 0));
  }
  if (route === 'POST /api/pokoje') {
    const body = await readBody(req);
    const quiz = SAMPLES.find((q) => q.id === body.quiz) ?? (user && store.quiz(user, body.quiz));
    if (!quiz) return json(res, 404, { error: 'Nie ma takiego quizu.' });
    if (!Object.hasOwn(MODES, String(body.mode))) throw new InputError('Wybierz tryb gry.');
    if (roomsMade.blocked(ip) || rooms.size >= MAX_ROOMS) return json(res, 429, { error: 'Za dużo otwartych gier. Spróbuj później.' });
    roomsMade.hit(ip);
    return json(res, 200, createRoom(quiz, body.mode, [3, 5, 7, 10].includes(body.minutes) ? body.minutes : 5));
  }

  const m = /^\/api\/quizy(?:\/([0-9a-f]{16}))?$/.exec(url.pathname);
  if (m) {
    if (!user) return json(res, 401, { error: 'Zaloguj się.' });
    const missing = () => json(res, 404, { error: 'Nie ma takiego quizu.' });
    if (req.method === 'GET' && m[1]) {
      const quiz = store.quiz(user, m[1]);
      return quiz ? json(res, 200, { title: quiz.title, questions: quiz.questions }) : missing();
    }
    if ((req.method === 'POST' && !m[1]) || (req.method === 'PUT' && m[1])) {
      const quiz = store.saveQuiz(user, m[1], await readBody(req));
      return quiz ? json(res, 200, summary(quiz)) : missing();
    }
    if (req.method === 'DELETE' && m[1]) return store.deleteQuiz(user, m[1]) ? json(res, 200, {}) : missing();
  }

  const qr = /^\/api\/qr\/(\d{6})$/.exec(url.pathname);
  if (qr && req.method === 'GET') {
    const code = qrcode(0, 'M');
    code.addData(`${isHttps(req) ? 'https' : 'http'}://${req.headers.host}/gra?kod=${qr[1]}`);
    code.make();
    res.writeHead(200, { 'content-type': 'image/svg+xml', 'cache-control': 'no-store' });
    return res.end(code.createSvgTag({ cellSize: 4, margin: 8, scalable: true }));
  }
  json(res, 404, { error: 'Nie ma takiego adresu.' });
}

async function files(req, res, url) {
  if (req.method !== 'GET' && req.method !== 'HEAD') return json(res, 405, { error: 'Niedozwolona metoda.' });
  let path;
  try { path = decodeURIComponent(url.pathname); } catch { return json(res, 400, { error: 'Zły adres.' }); }
  const file = PAGES.has(path) ? join(PUBLIC, 'index.html') : resolve(PUBLIC, `.${path}`);
  const info = file.startsWith(PUBLIC + sep) && !file.includes('\0') ? await stat(file).catch(() => null) : null;
  if (!info?.isFile()) {
    res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
    return res.end('Nie ma takiej strony.');
  }
  const etag = `"${info.size.toString(36)}-${info.mtimeMs.toString(36)}"`;
  const headers = { etag, 'cache-control': extname(file) === '.woff2' ? 'public, max-age=31536000' : 'no-cache', 'content-type': TYPES[extname(file)] ?? 'application/octet-stream' };
  if (req.headers['if-none-match'] === etag) { res.writeHead(304, headers); return res.end(); }
  res.writeHead(200, { ...headers, 'content-length': info.size });
  if (req.method === 'HEAD') return res.end();
  createReadStream(file).on('error', () => res.destroy()).pipe(res);
}

const server = http.createServer(async (req, res) => {
  res.setHeader('content-security-policy', "default-src 'self'; connect-src 'self' ws: wss:; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'");
  res.setHeader('x-content-type-options', 'nosniff');
  res.setHeader('referrer-policy', 'same-origin');
  try {
    const url = new URL(req.url, 'http://x');
    await (url.pathname.startsWith('/api/') ? api : files)(req, res, url);
  } catch (e) {
    const known = e instanceof InputError || e instanceof GameError;
    if (!known) console.error(e);
    if (res.headersSent) res.destroy();
    else json(res, known ? 400 : 500, { error: known ? e.message : 'Coś się zepsuło po stronie serwera.' });
  }
});

// --- pokoje ---

function createRoom(quiz, mode, minutes) {
  let code;
  do code = String(randomInt(100000, 1000000)); while (rooms.has(code));
  const hostToken = randomBytes(16).toString('hex');
  const entry = { hosts: new Set(), sockets: new Map(), hostSeen: Date.now(), dirty: new Set(), queued: false };
  // Zmiany z jednego obiegu pętli zdarzeń wysyłamy razem.
  const notify = (who) => {
    for (const id of who === 'all' ? entry.room.players.keys() : who) entry.dirty.add(id);
    if (entry.queued) return;
    entry.queued = true;
    setImmediate(() => flush(entry));
  };
  // Kopia quizu: edycja w trakcie gry niczego nie psuje.
  entry.room = new Room({ code, hostToken, mode, minutes, quiz: structuredClone({ title: quiz.title, questions: quiz.questions }), notify });
  rooms.set(code, entry);
  return { code, token: hostToken };
}

const send = (ws, msg) => { if (ws.readyState === ws.OPEN) ws.send(JSON.stringify(msg)); };

function flush(entry) {
  entry.queued = false;
  const { room } = entry;
  if (entry.hosts.size) {
    const s = room.viewHost();
    for (const ws of entry.hosts) send(ws, { t: 'state', s });
  }
  for (const id of entry.dirty) {
    const ws = entry.sockets.get(id);
    if (ws && room.players.has(id)) send(ws, { t: 'state', s: room.viewPlayer(id) });
  }
  entry.dirty.clear();
}

function closeRoom(entry, reason) {
  entry.room.dispose();
  rooms.delete(entry.room.code);
  for (const ws of [...entry.hosts, ...entry.sockets.values()]) { send(ws, { t: 'closed', reason }); ws.close(); }
}

setInterval(() => {
  const now = Date.now();
  for (const e of rooms.values()) {
    if (e.hosts.size) e.hostSeen = now;
    if (now - e.hostSeen > HOST_GONE_MS || now - e.room.createdAt > ROOM_MAX_MS) closeRoom(e, 'Prowadzący zakończył grę.');
  }
}, 30_000).unref();

// --- WebSocket ---

const wss = new WebSocketServer({ noServer: true, maxPayload: 4096 });

server.on('upgrade', (req, socket, head) => {
  // Bez tego reset połączenia przy odmowie zakończyłby cały proces.
  socket.on('error', () => {});
  let origin;
  try { origin = new URL(req.headers.origin).host; } catch { /* brak lub zły nagłówek */ }
  if (req.url !== '/ws' || origin !== req.headers.host) return socket.end('HTTP/1.1 403 Forbidden\r\n\r\n');
  wss.handleUpgrade(req, socket, head, (ws) => wss.emit('connection', ws, req));
});

function attachPlayer(ws, entry, player) {
  const old = entry.sockets.get(player.id);
  entry.sockets.set(player.id, ws);
  Object.assign(ws, { entry, playerId: player.id });
  if (old && old !== ws) { send(old, { t: 'closed', reason: 'Grasz już w innej karcie.' }); old.close(); }
}

function handle(ws, msg) {
  if (!ws.entry) {
    if (badCodes.blocked(ws.ip)) throw new GameError('Za dużo prób. Odczekaj minutę.');
    const entry = rooms.get(String(msg.code));
    if (!entry) {
      badCodes.hit(ws.ip);
      return send(ws, { t: 'closed', reason: 'Nie ma gry z tym kodem. Sprawdź cyfry na ekranie prowadzącego.' });
    }
    const { room } = entry;
    if (msg.t === 'host') {
      if (msg.token !== room.hostToken) return send(ws, { t: 'closed', reason: 'Tę grę prowadzi ktoś inny.' });
      ws.entry = entry;
      ws.isHost = true;
      entry.hosts.add(ws);
      entry.hostSeen = Date.now();
      send(ws, { t: 'state', s: room.viewHost() });
    } else if (msg.t === 'join') {
      const p = room.join(msg.name, msg.avatar);
      attachPlayer(ws, entry, p);
      send(ws, { t: 'joined', id: p.id, token: p.token, name: p.name });
    } else if (msg.t === 'back') {
      const p = room.reconnect(String(msg.id), msg.token);
      if (!p) return send(ws, { t: 'gone' });
      attachPlayer(ws, entry, p);
      send(ws, { t: 'state', s: room.viewPlayer(p.id) });
    }
    return;
  }
  const { room } = ws.entry;
  if (ws.isHost) {
    if (msg.t === 'start') room.start();
    else if (msg.t === 'next') room.next({ phase: msg.phase, index: msg.index });
    else if (msg.t === 'finish') room.finish();
    else if (msg.t === 'close') closeRoom(ws.entry, 'Prowadzący zakończył grę.');
    else if (msg.t === 'kick') {
      const id = String(msg.id);
      const target = ws.entry.sockets.get(id);
      room.remove(id);
      ws.entry.sockets.delete(id);
      if (target) { send(target, { t: 'closed', reason: 'Prowadzący usunął Cię z gry.' }); target.close(); }
    }
    return;
  }
  if (msg.t === 'answer') room.answer(ws.playerId, msg.i);
  else if (msg.t === 'choose') room.choose(ws.playerId, msg.i);
  else if (msg.t === 'target') room.pickTarget(ws.playerId, String(msg.id));
  else if (msg.t === 'next') room.nextQuestion(ws.playerId);
}

wss.on('connection', (ws, req) => {
  ws.ip = clientIp(req);
  ws.alive = true;
  let budget = 40;
  const refill = setInterval(() => { budget = 40; }, 2000);
  ws.on('pong', () => { ws.alive = true; });
  ws.on('error', () => {});
  ws.on('message', (data) => {
    if (--budget < 0) return ws.close(1008);
    let msg;
    try { msg = JSON.parse(data); } catch { return; }
    if (!msg || typeof msg !== 'object') return;
    try {
      handle(ws, msg);
    } catch (e) {
      if (!(e instanceof GameError)) console.error(e);
      send(ws, { t: 'error', text: e instanceof GameError ? e.message : 'Coś się zepsuło. Spróbuj jeszcze raz.' });
    }
  });
  ws.on('close', () => {
    clearInterval(refill);
    const { entry } = ws;
    if (!entry) return;
    if (ws.isHost) { entry.hosts.delete(ws); entry.hostSeen = Date.now(); }
    else if (entry.sockets.get(ws.playerId) === ws) {
      entry.sockets.delete(ws.playerId);
      entry.room.disconnect(ws.playerId);
    }
  });
});

setInterval(() => {
  for (const ws of wss.clients) {
    if (!ws.alive) { ws.terminate(); continue; }
    ws.alive = false;
    ws.ping();
  }
}, 20_000).unref();

server.listen(PORT, HOST, () => console.log(`Bzik działa: http://localhost:${server.address().port}`));
for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, () => process.exit(0));
