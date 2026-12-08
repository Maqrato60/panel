#!/usr/bin/env node
'use strict';
/* Lokalny serwer KryptoPortfela: aplikacja + konta + połączenie z Binance.
 * Bez zewnętrznych zależności (Node.js 18+).
 *
 * Użycie: node server/index.js [port]
 *   PORT, HOST          – domyślnie 8080 i 127.0.0.1 (tylko ten komputer)
 *   KP_DATA_DIR         – gdzie trzymać dane kont (domyślnie ./data)
 *   KP_TRUST_PROXY=1    – gdy serwer stoi za reverse proxy z HTTPS */
const http = require('http');
const fs = require('fs');
const path = require('path');
const auth = require('./auth');
const store = require('./store');
const binance = require('./binance');
const { HttpError } = auth;

const ROOT = path.join(__dirname, '..');
const PORT = Number(process.argv[2] || process.env.PORT || 8080);
const HOST = process.env.HOST || '127.0.0.1';
const TRUST_PROXY = process.env.KP_TRUST_PROXY === '1';

// Udostępniamy WYŁĄCZNIE pliki aplikacji – nigdy server/ ani data/.
const PUBLIC_FILES = new Set(['index.html', 'style.css', 'manifest.webmanifest', 'sw.js']);
const PUBLIC_DIRS = ['js', 'icons'];
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.webmanifest': 'application/manifest+json', '.svg': 'image/svg+xml', '.png': 'image/png',
};
const CONNECT = [
  "'self'", 'https://api.coingecko.com', 'https://mempool.space', 'https://litecoinspace.org', 'https://api.blockchair.com',
  'https://ethereum-rpc.publicnode.com', 'https://bsc-rpc.publicnode.com', 'https://solana-rpc.publicnode.com',
  'https://ethereum-sepolia-rpc.publicnode.com', 'https://bsc-testnet-rpc.publicnode.com',
  'https://coin-images.coingecko.com', 'https://assets.coingecko.com',
].join(' ');
const CSP = `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src ${CONNECT}; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'`;
const SEC_HEADERS = {
  'content-security-policy': CSP,
  'x-content-type-options': 'nosniff',
  'referrer-policy': 'no-referrer',
  'x-frame-options': 'DENY',
  'permissions-policy': 'camera=(), microphone=(), geolocation=()',
};

function send(res, status, body, headers = {}) {
  const isObj = typeof body === 'object' && !Buffer.isBuffer(body);
  res.writeHead(status, {
    ...SEC_HEADERS,
    'cache-control': 'no-store',
    ...(isObj ? { 'content-type': 'application/json; charset=utf-8' } : {}),
    ...headers,
  });
  res.end(isObj ? JSON.stringify(body) : body);
}

function serveStatic(req, res, pathname) {
  let p = pathname === '/' ? 'index.html' : pathname.replace(/^\/+/, '');
  const parts = p.split('/');
  const allowed = (parts.length === 1 && PUBLIC_FILES.has(p))
    || (parts.length > 1 && PUBLIC_DIRS.includes(parts[0]) && parts.every((s) => s && !s.startsWith('.')));
  if (!allowed) return send(res, 404, 'Nie znaleziono', { 'content-type': 'text/plain; charset=utf-8' });
  const file = path.join(ROOT, ...parts);
  if (!file.startsWith(ROOT + path.sep)) return send(res, 404, 'Nie znaleziono');
  fs.readFile(file, (err, data) => {
    if (err) return send(res, 404, 'Nie znaleziono', { 'content-type': 'text/plain; charset=utf-8' });
    send(res, 200, data, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-cache' });
  });
}

/* ---------- API ---------- */
function readBody(req, limit = 2 * 1024 * 1024) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > limit) { reject(new HttpError(413, 'Za dużo danych.')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => {
      if (!chunks.length) return resolve({});
      try { resolve(JSON.parse(Buffer.concat(chunks).toString('utf8'))); } catch { reject(new HttpError(400, 'Nieprawidłowe dane.')); }
    });
    req.on('error', reject);
  });
}
const cookies = (req) => Object.fromEntries((req.headers.cookie || '').split(';').map((c) => c.trim().split('=')).filter((x) => x[0]));
const isHttps = (req) => (TRUST_PROXY && req.headers['x-forwarded-proto'] === 'https') || !!req.socket.encrypted;
const clientIp = (req) => (TRUST_PROXY && String(req.headers['x-forwarded-for'] || '').split(',')[0].trim()) || req.socket.remoteAddress || '?';
function sessionCookie(req, token, maxAge) {
  return `kp_session=${token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${maxAge}${isHttps(req) ? '; Secure' : ''}`;
}

function csrfOk(req) {
  // Każde żądanie zmieniające dane musi pochodzić z naszej strony.
  if (req.headers['x-kp'] !== '1') return false;
  const origin = req.headers.origin;
  if (!origin) return true; // nagłówek x-kp i tak wymusza zapytanie z JS tej samej strony (CORS)
  try { return new URL(origin).host === req.headers.host; } catch { return false; }
}

async function api(req, res, pathname) {
  const method = req.method;
  if (method !== 'GET' && !csrfOk(req)) throw new HttpError(403, 'Odrzucono żądanie (ochrona CSRF).');
  const token = cookies(req).kp_session;
  const session = auth.getSession(token);
  const need = () => { if (!session) throw new HttpError(401, 'Zaloguj się.'); return session; };
  const body = method === 'GET' || method === 'DELETE' ? {} : await readBody(req);
  const url = new URL(req.url, 'http://x');

  switch (`${method} ${pathname}`) {
    case 'GET /api/health': return send(res, 200, { ok: true, accounts: true });
    case 'POST /api/register':
    case 'POST /api/login': {
      const fn = pathname === '/api/register' ? auth.register : auth.login;
      const { user, token: t } = await fn(body.email, body.password, clientIp(req));
      return send(res, 200, { email: user.email }, { 'set-cookie': sessionCookie(req, t, 30 * 24 * 3600) });
    }
    case 'POST /api/logout':
      auth.endSession(token);
      return send(res, 200, { ok: true }, { 'set-cookie': sessionCookie(req, '', 0) });
    case 'GET /api/me': {
      if (!session) return send(res, 200, { email: null });
      return send(res, 200, { email: store.getUser(session.userId).email });
    }
    case 'GET /api/data': {
      const ud = store.getUserData(need().userId);
      return send(res, 200, { rev: ud.rev, data: ud.data });
    }
    case 'PUT /api/data': {
      const s = need();
      const ud = store.getUserData(s.userId);
      if (body.rev !== ud.rev) return send(res, 409, { error: 'Dane zmieniły się na innym urządzeniu.', rev: ud.rev, data: ud.data });
      if (!body.data || typeof body.data !== 'object' || Array.isArray(body.data)) throw new HttpError(400, 'Nieprawidłowe dane.');
      ud.data = body.data;
      ud.rev += 1;
      ud.updated = Date.now();
      store.saveUserData(s.userId, ud);
      return send(res, 200, { rev: ud.rev });
    }
    case 'POST /api/password':
      await auth.changePassword(need(), token, body.oldPassword, body.newPassword);
      return send(res, 200, { ok: true });
    case 'POST /api/account/delete':
      await auth.deleteAccount(need(), body.password);
      return send(res, 200, { ok: true }, { 'set-cookie': sessionCookie(req, '', 0) });

    case 'GET /api/exchange/status': return send(res, 200, binance.status(need()));
    case 'POST /api/exchange/connect': return send(res, 200, await binance.connect(need(), body));
    case 'POST /api/exchange/disconnect': binance.disconnect(need()); return send(res, 200, { ok: true });
    case 'GET /api/exchange/balances': return send(res, 200, await binance.balances(need()));
    case 'GET /api/exchange/open-orders': return send(res, 200, await binance.openOrders(need()));
    case 'GET /api/exchange/orders': return send(res, 200, await binance.orderHistory(need(), url.searchParams.get('symbol')));
    case 'POST /api/exchange/order': return send(res, 200, await binance.placeOrder(need(), body));
    case 'POST /api/exchange/cancel': return send(res, 200, await binance.cancelOrder(need(), body));
    default: throw new HttpError(404, 'Nie ma takiej funkcji.');
  }
}

const server = http.createServer(async (req, res) => {
  let pathname;
  try {
    pathname = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  } catch {
    return send(res, 400, 'Zły adres');
  }
  if (pathname.startsWith('/api/')) {
    try {
      await api(req, res, pathname);
    } catch (e) {
      const status = e.status || 500;
      if (status === 500) console.error(e);
      if (!res.headersSent) send(res, status, { error: status === 500 ? 'Błąd serwera.' : e.message });
    }
    return;
  }
  if (req.method !== 'GET' && req.method !== 'HEAD') return send(res, 405, 'Metoda niedozwolona');
  serveStatic(req, res, pathname);
});

if (require.main === module || process.env.KP_START === '1') {
  server.listen(PORT, HOST, () => {
    console.log(`\n  KryptoPortfel działa:  http://localhost:${PORT}`);
    console.log(`  Dane kont:             ${store.DATA_DIR}`);
    console.log('\n  Otwórz adres w Chrome lub Edge i kliknij „Zainstaluj”, aby mieć aplikację na pulpicie.');
    console.log('  Zatrzymanie: Ctrl+C\n');
    if (HOST !== '127.0.0.1' && HOST !== 'localhost' && !TRUST_PROXY) {
      console.warn('  UWAGA: serwer jest dostępny w sieci bez HTTPS. Do użytku poza tym komputerem postaw go za proxy z HTTPS (KP_TRUST_PROXY=1).\n');
    }
  });
}

module.exports = server;
