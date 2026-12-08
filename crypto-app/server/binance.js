'use strict';
/* Integracja z giełdą Binance (Spot) – prawdziwe zlecenia.
 * Obsługuje też Binance Spot Testnet (testnet.binance.vision) do bezpiecznych prób.
 *
 * Bezpieczeństwo:
 *  - klucz API i sekret są szyfrowane hasłem użytkownika (AES-256-GCM),
 *  - na prawdziwej giełdzie odrzucamy klucze z włączonymi wypłatami,
 *  - sekret nigdy nie trafia do przeglądarki. */
const crypto = require('crypto');
const store = require('./store');
const { HttpError, encrypt, decrypt } = require('./auth');

const BASES = {
  main: process.env.BINANCE_BASE || 'https://api.binance.com',
  test: process.env.BINANCE_TESTNET_BASE || 'https://testnet.binance.vision',
};
const offsets = { main: null, test: null };
const symbolCache = new Map(); // `${net}:${symbol}` -> { t, info }

const net = (cfg) => (cfg.testnet ? 'test' : 'main');

async function syncTime(n) {
  const r = await fetch(`${BASES[n]}/api/v3/time`, { signal: AbortSignal.timeout(10000) });
  const { serverTime } = await r.json();
  offsets[n] = serverTime - Date.now();
}

async function bReq(cfg, method, path, params = {}, { signed = true, retry = true } = {}) {
  const n = net(cfg);
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== null && v !== '') q.set(k, String(v));
  const headers = {};
  if (signed) {
    if (offsets[n] === null) await syncTime(n).catch(() => { offsets[n] = 0; });
    q.set('recvWindow', '10000');
    q.set('timestamp', String(Date.now() + offsets[n]));
    q.set('signature', crypto.createHmac('sha256', cfg.apiSecret).update(q.toString()).digest('hex'));
    headers['X-MBX-APIKEY'] = cfg.apiKey;
  }
  let res;
  try {
    res = await fetch(`${BASES[n]}${path}?${q}`, { method, headers, signal: AbortSignal.timeout(15000) });
  } catch (e) {
    throw new HttpError(502, 'Nie można połączyć się z Binance. Sprawdź internet.');
  }
  const text = await res.text();
  let body;
  try { body = JSON.parse(text); } catch { body = { msg: text.slice(0, 200) }; }
  if (!res.ok) {
    if (body.code === -1021 && retry) { // zegar się rozjechał
      await syncTime(n).catch(() => {});
      return bReq(cfg, method, path, params, { signed, retry: false });
    }
    throw new HttpError(res.status === 429 || res.status === 418 ? 429 : 400, translate(body));
  }
  return body;
}

function translate(body) {
  const map = {
    '-2014': 'Nieprawidłowy format klucza API.',
    '-2015': 'Klucz API jest nieprawidłowy, nie ma uprawnień albo Twój adres IP nie jest dozwolony.',
    '-1022': 'Nieprawidłowy sekret API (błędny podpis).',
    '-2010': 'Giełda odrzuciła zlecenie',
    '-2011': 'Nie można anulować – zlecenie już nie istnieje lub zostało zrealizowane.',
    '-1013': 'Zlecenie nie spełnia wymagań giełdy (minimalna ilość lub wartość)',
    '-1121': 'Ta para handlowa nie istnieje na Binance.',
    '-1003': 'Za dużo zapytań do Binance – odczekaj chwilę.',
  };
  const base = map[String(body.code)];
  if (!base) return `Binance: ${body.msg || 'nieznany błąd'}`;
  return ['-2010', '-1013'].includes(String(body.code)) && body.msg ? `${base}: ${body.msg}` : base;
}

/* ---------- konfiguracja użytkownika ---------- */
function getCfg(session) {
  const ud = store.getUserData(session.userId);
  if (!ud.exchange) throw new HttpError(400, 'Najpierw podłącz konto Binance.');
  try {
    return { ...decrypt(ud.exchange, session.encKey), meta: ud.exchangeMeta };
  } catch {
    throw new HttpError(401, 'Nie można odszyfrować kluczy – zaloguj się ponownie.');
  }
}

/* ---------- filtry giełdy (ilość, cena, minimalna wartość) ---------- */
async function symbolInfo(cfg, symbol) {
  const key = `${net(cfg)}:${symbol}`;
  const hit = symbolCache.get(key);
  if (hit && Date.now() - hit.t < 3600_000) return hit.info;
  const d = await bReq(cfg, 'GET', '/api/v3/exchangeInfo', { symbol }, { signed: false });
  const s = d.symbols?.[0];
  if (!s) throw new HttpError(400, 'Ta para handlowa nie istnieje na Binance.');
  const f = Object.fromEntries(s.filters.map((x) => [x.filterType, x]));
  const info = {
    symbol: s.symbol, status: s.status, baseAsset: s.baseAsset, quoteAsset: s.quoteAsset,
    stepSize: f.LOT_SIZE?.stepSize || '0.00000001', minQty: Number(f.LOT_SIZE?.minQty || 0),
    marketStep: f.MARKET_LOT_SIZE?.stepSize && Number(f.MARKET_LOT_SIZE.stepSize) > 0 ? f.MARKET_LOT_SIZE.stepSize : null,
    tickSize: f.PRICE_FILTER?.tickSize || '0.01',
    minNotional: Number(f.NOTIONAL?.minNotional ?? f.MIN_NOTIONAL?.minNotional ?? 0),
    quotePrecision: s.quoteAssetPrecision ?? s.quotePrecision ?? 8,
  };
  symbolCache.set(key, { t: Date.now(), info });
  return info;
}

const decimals = (step) => {
  const s = String(step);
  if (!s.includes('.')) return 0;
  return s.split('.')[1].replace(/0+$/, '').length;
};
function floorToStep(value, step) {
  const st = Number(step);
  if (!(st > 0)) return String(value);
  const d = decimals(step);
  const v = Math.floor(value / st + 1e-9) * st;
  return v.toFixed(d);
}

/* ---------- operacje ---------- */
async function connect(session, { apiKey, apiSecret, testnet }) {
  apiKey = String(apiKey || '').trim();
  apiSecret = String(apiSecret || '').trim();
  if (!/^[A-Za-z0-9]{16,128}$/.test(apiKey) || !/^[A-Za-z0-9]{16,128}$/.test(apiSecret)) {
    throw new HttpError(400, 'Klucz API i sekret to długie ciągi liter i cyfr – skopiuj je dokładnie z Binance.');
  }
  const cfg = { apiKey, apiSecret, testnet: !!testnet };
  const account = await bReq(cfg, 'GET', '/api/v3/account', { omitZeroBalances: 'true' });
  let canTrade = !!account.canTrade;
  if (!cfg.testnet) {
    let r;
    try {
      r = await bReq(cfg, 'GET', '/sapi/v1/account/apiRestrictions');
    } catch {
      throw new HttpError(400, 'Nie udało się sprawdzić uprawnień klucza. Dla bezpieczeństwa klucz nie został zapisany.');
    }
    if (r.enableWithdrawals) {
      throw new HttpError(400, 'Ten klucz ma włączone WYPŁATY. Ze względów bezpieczeństwa utwórz nowy klucz z wyłączonymi wypłatami (zaznacz tylko „Enable Spot & Margin Trading”).');
    }
    canTrade = canTrade && !!r.enableSpotAndMarginTrading;
  }
  const ud = store.getUserData(session.userId);
  ud.exchange = encrypt({ apiKey, apiSecret, testnet: cfg.testnet }, session.encKey);
  ud.exchangeMeta = { exchange: 'binance', testnet: cfg.testnet, canTrade, keyHint: `${apiKey.slice(0, 4)}…${apiKey.slice(-4)}`, connectedAt: Date.now() };
  store.saveUserData(session.userId, ud);
  return ud.exchangeMeta;
}

function disconnect(session) {
  const ud = store.getUserData(session.userId);
  ud.exchange = null;
  ud.exchangeMeta = null;
  store.saveUserData(session.userId, ud);
}

async function balances(session) {
  const cfg = getCfg(session);
  const a = await bReq(cfg, 'GET', '/api/v3/account', { omitZeroBalances: 'true' });
  return {
    canTrade: !!a.canTrade && cfg.meta?.canTrade !== false,
    balances: a.balances
      .map((b) => ({ asset: b.asset, free: Number(b.free), locked: Number(b.locked) }))
      .filter((b) => b.free + b.locked > 0),
  };
}

async function openOrders(session) {
  const cfg = getCfg(session);
  return bReq(cfg, 'GET', '/api/v3/openOrders');
}

async function orderHistory(session, symbol) {
  const cfg = getCfg(session);
  checkSymbol(symbol);
  const list = await bReq(cfg, 'GET', '/api/v3/allOrders', { symbol, limit: 20 });
  return list.reverse();
}

function checkSymbol(symbol) {
  if (!/^[A-Z0-9]{5,20}$/.test(String(symbol || ''))) throw new HttpError(400, 'Nieprawidłowa para handlowa.');
}

async function placeOrder(session, body) {
  const cfg = getCfg(session);
  if (cfg.meta && cfg.meta.canTrade === false) throw new HttpError(400, 'Klucz API nie ma uprawnień do handlu (włącz „Enable Spot & Margin Trading”).');
  const { symbol, side, type } = body;
  checkSymbol(symbol);
  if (!['BUY', 'SELL'].includes(side)) throw new HttpError(400, 'Nieprawidłowa strona zlecenia.');
  if (!['MARKET', 'LIMIT'].includes(type)) throw new HttpError(400, 'Nieprawidłowy typ zlecenia.');
  const info = await symbolInfo(cfg, symbol);
  if (info.status !== 'TRADING') throw new HttpError(400, `Handel parą ${symbol} jest obecnie wstrzymany.`);

  const params = { symbol, side, type, newOrderRespType: 'FULL' };
  let price;
  if (type === 'LIMIT') {
    price = Number(body.price);
    if (!(price > 0)) throw new HttpError(400, 'Podaj cenę limitu.');
    params.price = floorToStep(price, info.tickSize);
    params.timeInForce = 'GTC';
    price = Number(params.price);
  } else {
    const t = await bReq(cfg, 'GET', '/api/v3/ticker/price', { symbol }, { signed: false });
    price = Number(t.price);
  }

  let notional;
  if (type === 'MARKET' && body.quoteOrderQty != null) {
    const q = Number(body.quoteOrderQty);
    if (!(q > 0)) throw new HttpError(400, 'Podaj kwotę.');
    params.quoteOrderQty = q.toFixed(Math.min(info.quotePrecision, 2));
    notional = Number(params.quoteOrderQty);
  } else {
    const qty = Number(body.quantity);
    if (!(qty > 0)) throw new HttpError(400, 'Podaj ilość.');
    params.quantity = floorToStep(qty, type === 'MARKET' && info.marketStep ? info.marketStep : info.stepSize);
    if (Number(params.quantity) < info.minQty || Number(params.quantity) <= 0) {
      throw new HttpError(400, `Za mała ilość. Minimum na Binance: ${info.minQty} ${info.baseAsset}.`);
    }
    notional = Number(params.quantity) * price;
  }
  if (info.minNotional && notional < info.minNotional) {
    throw new HttpError(400, `Za mała wartość zlecenia. Minimum na Binance: ${info.minNotional} ${info.quoteAsset}.`);
  }

  const o = await bReq(cfg, 'POST', '/api/v3/order', params);
  const qtyDone = Number(o.executedQty || 0);
  const quoteDone = Number(o.cummulativeQuoteQty || 0);
  return {
    orderId: o.orderId, symbol: o.symbol, side: o.side, type: o.type, status: o.status,
    price: Number(o.price || 0), origQty: Number(o.origQty || 0),
    executedQty: qtyDone, quoteQty: quoteDone, avgPrice: qtyDone > 0 ? quoteDone / qtyDone : null,
  };
}

async function cancelOrder(session, { symbol, orderId }) {
  const cfg = getCfg(session);
  checkSymbol(symbol);
  if (!/^\d{1,20}$/.test(String(orderId))) throw new HttpError(400, 'Nieprawidłowe zlecenie.');
  return bReq(cfg, 'DELETE', '/api/v3/order', { symbol, orderId });
}

function status(session) {
  const ud = store.getUserData(session.userId);
  return ud.exchange ? { connected: true, ...ud.exchangeMeta } : { connected: false };
}

module.exports = { connect, disconnect, balances, openOrders, orderHistory, placeOrder, cancelOrder, status, floorToStep };
