'use strict';

/* =========================================================
 * KryptoPortfel – rdzeń: stan, zapis danych, formatowanie, API
 * Wszystkie kwoty przechowywane są wewnętrznie w USD.
 * ========================================================= */

const APP_VERSION = '3.1.0';
const CHANGELOG = [
  {
    v: '3.1.0', date: '2026-12-08', items: [
      'Aplikacja na komputer z instalatorem (Windows): własne okno, skróty na pulpicie i w menu Start, deinstalator',
      'Wbudowany serwer kont – nie trzeba już uruchamiać start.bat',
      'Nowe powitanie opisujące handel na Binance i własny portfel',
    ],
  },
  {
    v: '3.0.0', date: '2026-12-08', items: [
      'Konta użytkowników: rejestracja, logowanie i synchronizacja danych',
      'Prawdziwy handel na Binance (oraz Binance Testnet) – klucze API szyfrowane Twoim hasłem',
      'Mój portfel: własne klucze BTC, ETH i BNB – odbieranie i wysyłanie, fraza seed zgodna z Exodusem/Ledgerem',
      'Sieć testowa dla portfela i giełdy – bezpieczna nauka bez prawdziwych pieniędzy',
      'Nowa nawigacja i potwierdzenia przed każdą prawdziwą operacją',
    ],
  },
  {
    v: '2.0.0', date: '2026-12-08', items: [
      'Aplikacja do zainstalowania (PWA) – działa w osobnym oknie i offline',
      'Handel na koncie demo: zlecenia rynkowe i z limitem, prowizja 0,1%',
      'Portfele: adresy BTC, ETH, LTC, DOGE, SOL, BNB z saldem z blockchaina i kodem QR',
      'Ekran „Co nowego” po każdym wejściu: zmiany cen i portfela od ostatniej wizyty',
      'Wykres wartości portfela w czasie',
      'Statystyki rynku, liderzy wzrostów i spadków',
      'Zapamiętane ostatnie kursy – aplikacja startuje od razu, także bez internetu',
      'Powiadomienia o nowej wersji aplikacji',
    ],
  },
  {
    v: '1.0.0', date: '2026-12-08', items: [
      'Śledzenie portfela, kursy na żywo, transakcje, alerty cenowe, USD/PLN',
    ],
  },
];

const API = 'https://api.coingecko.com/api/v3';
const REFRESH_MS = 60_000;
const STORE_KEY = 'kryptoportfel.v1';
const CACHE_KEY = 'kryptoportfel.cache';
const TRADE_FEE = 0.001; // 0,1%
const COLORS = ['#6c8cff', '#22c55e', '#f59e0b', '#ef4444', '#a855f7', '#06b6d4', '#ec4899', '#84cc16', '#f97316', '#64748b'];

/* ---------- Stan ---------- */
const state = {
  data: loadData(),
  market: [],
  byId: new Map(),
  global: null,
  usdPln: 3.7,
  source: 'none',      // live | cache | demo
  updatedAt: null,
  prevVisit: null,     // ostatnia wizyta sprzed uruchomienia
  dialogCoin: null,
  dialogDays: 7,
};
state.prevVisit = state.data.lastVisit;

function defaultData() {
  return {
    schema: 2,
    transactions: [],
    watchlist: ['bitcoin', 'ethereum'],
    alerts: [],
    currency: 'usd',
    account: { cashUsd: 10000, startUsd: 10000, created: Date.now() },
    orders: [],
    wallets: [],
    snapshots: [],
    lastVisit: null,
    seenVersion: null,
    tab: 'dashboard',
  };
}
function migrate(raw) {
  const def = defaultData();
  const d = { ...def, ...(raw && typeof raw === 'object' ? raw : {}) };
  for (const k of ['transactions', 'watchlist', 'alerts', 'orders', 'wallets', 'snapshots']) {
    if (!Array.isArray(d[k])) d[k] = def[k];
  }
  d.account = { ...def.account, ...(raw?.account || {}) };
  if (!['usd', 'pln'].includes(d.currency)) d.currency = 'usd';
  d.schema = 2;
  return d;
}
function loadData() {
  try {
    return migrate(JSON.parse(localStorage.getItem(STORE_KEY)));
  } catch {
    return defaultData();
  }
}
function saveData() {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(state.data));
  } catch (e) {
    toast('Nie udało się zapisać danych (brak miejsca w przeglądarce?)');
  }
  if (typeof onDataSaved === 'function') onDataSaved();
}

/* ---------- Pomocnicze ---------- */
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const isLive = () => state.source === 'live';
const today = () => new Date().toISOString().slice(0, 10);

const rate = () => (state.data.currency === 'pln' ? state.usdPln : 1);
const toDisp = (usd) => usd * rate();
const fromDisp = (v) => v / rate();
const curCode = () => state.data.currency.toUpperCase();

function fmtMoney(usd, opts = {}) {
  if (usd == null || isNaN(usd)) return '–';
  const v = toDisp(usd);
  const abs = Math.abs(v);
  const digits = opts.digits ?? (abs >= 1000 ? 0 : abs >= 1 ? 2 : abs >= 0.01 ? 4 : 8);
  return new Intl.NumberFormat('pl-PL', {
    style: 'currency', currency: curCode(),
    minimumFractionDigits: Math.min(digits, 2), maximumFractionDigits: digits,
  }).format(v);
}
function fmtCompact(usd) {
  if (usd == null || isNaN(usd)) return '–';
  return new Intl.NumberFormat('pl-PL', {
    style: 'currency', currency: curCode(), notation: 'compact', maximumFractionDigits: 2,
  }).format(toDisp(usd));
}
const fmtNum = (n, max = 8) => (n == null || isNaN(n) ? '–' : new Intl.NumberFormat('pl-PL', { maximumFractionDigits: max }).format(n));
function fmtPct(p) {
  if (p == null || isNaN(p)) return '<span>–</span>';
  const cls = p >= 0 ? 'up' : 'down';
  return `<span class="${cls}">${p >= 0 ? '+' : ''}${p.toFixed(2)}%</span>`;
}
function signedMoney(usd) {
  if (usd == null || isNaN(usd)) return '–';
  const cls = usd >= 0 ? 'up' : 'down';
  return `<span class="${cls}">${usd >= 0 ? '+' : ''}${fmtMoney(usd, { digits: 2 })}</span>`;
}
function timeAgo(t) {
  const s = Math.round((Date.now() - t) / 1000);
  if (s < 60) return 'przed chwilą';
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min temu`;
  const h = Math.round(m / 60);
  if (h < 48) return `${h} godz. temu`;
  return `${Math.round(h / 24)} dni temu`;
}
function coinCell(c) {
  const img = c.image
    ? `<img src="${esc(c.image)}" alt="" loading="lazy">`
    : `<span class="ph">${esc(String(c.symbol || '?').slice(0, 4).toUpperCase())}</span>`;
  return `<div class="coin">${img}<div><div>${esc(c.name)}</div><div class="sym">${esc(c.symbol)}</div></div></div>`;
}
const coinSym = (id) => (state.byId.get(id)?.symbol || id).toUpperCase();
const coinName = (id) => state.byId.get(id)?.name || id;

function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), 5000);
}
function notify(msg) {
  toast('🔔 ' + msg);
  if ('Notification' in window && Notification.permission === 'granted') {
    try { new Notification('KryptoPortfel', { body: msg, icon: 'icons/icon-192.png' }); } catch { /* np. iOS */ }
  }
}

async function getJSON(url, init) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 15000);
  try {
    const res = await fetch(url, { ...init, signal: ctrl.signal, headers: { accept: 'application/json', ...(init?.headers || {}) } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}
const postJSON = (url, body) => getJSON(url, { method: 'POST', body: JSON.stringify(body), headers: { 'content-type': 'application/json' } });

/* ---------- Dane przykładowe (tryb demo) ---------- */
const DEMO_COINS = [
  ['bitcoin', 'Bitcoin', 'btc', 98000, 1.95e12],
  ['ethereum', 'Ethereum', 'eth', 3600, 4.3e11],
  ['tether', 'Tether', 'usdt', 1, 1.4e11],
  ['solana', 'Solana', 'sol', 210, 1.0e11],
  ['binancecoin', 'BNB', 'bnb', 690, 1.0e11],
  ['ripple', 'XRP', 'xrp', 2.3, 1.3e11],
  ['usd-coin', 'USDC', 'usdc', 1, 4.5e10],
  ['cardano', 'Cardano', 'ada', 0.95, 3.4e10],
  ['dogecoin', 'Dogecoin', 'doge', 0.38, 5.6e10],
  ['avalanche-2', 'Avalanche', 'avax', 42, 1.7e10],
  ['polkadot', 'Polkadot', 'dot', 8.5, 1.3e10],
  ['chainlink', 'Chainlink', 'link', 23, 1.4e10],
  ['litecoin', 'Litecoin', 'ltc', 110, 8.2e9],
  ['polygon-ecosystem-token', 'POL (ex-MATIC)', 'pol', 0.55, 4.2e9],
];
function seeded(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32);
}
function demoSeries(id, base, points, vol) {
  if (base === 1) vol = 0.001; // stablecoiny
  const rnd = seeded([...id].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) + Math.floor(Date.now() / REFRESH_MS));
  const arr = [];
  let p = base;
  for (let i = 0; i < points; i++) {
    p *= 1 + (rnd() - 0.5) * vol;
    arr.push(p);
  }
  const k = base / arr[arr.length - 1];
  return arr.map((v) => v * k * (1 + (rnd() - 0.5) * vol * 0.2));
}
function demoMarket() {
  return DEMO_COINS.map(([id, name, symbol, price, cap], i) => {
    const spark = demoSeries(id, price, 168, 0.012);
    const cur = spark[spark.length - 1];
    return {
      id, name, symbol, image: null, market_cap_rank: i + 1,
      current_price: cur, market_cap: cap * (cur / price), total_volume: cap * 0.04,
      high_24h: Math.max(...spark.slice(-24)), low_24h: Math.min(...spark.slice(-24)),
      price_change_percentage_24h_in_currency: (cur / spark[spark.length - 25] - 1) * 100,
      price_change_percentage_7d_in_currency: (cur / spark[0] - 1) * 100,
      ath: price * 1.3, sparkline_in_7d: { price: spark },
    };
  });
}
function demoGlobal(market) {
  const cap = market.reduce((s, c) => s + (c.market_cap || 0), 0);
  return {
    total_market_cap: { usd: cap / 0.9 },
    total_volume: { usd: market.reduce((s, c) => s + (c.total_volume || 0), 0) },
    market_cap_percentage: { btc: ((market.find((c) => c.id === 'bitcoin')?.market_cap || 0) / (cap / 0.9)) * 100 },
    market_cap_change_percentage_24h_usd: 0.8,
  };
}

/* ---------- Zapamiętane kursy ---------- */
function saveCache() {
  const slim = state.market.map((c) => ({
    ...c,
    sparkline_in_7d: { price: (c.sparkline_in_7d?.price || []).filter((_, i) => i % 4 === 0) },
  }));
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify({ t: state.updatedAt, usdPln: state.usdPln, global: state.global, market: slim }));
  } catch { /* brak miejsca – pomijamy cache */ }
}
function loadCache() {
  try {
    const c = JSON.parse(localStorage.getItem(CACHE_KEY));
    return c && Array.isArray(c.market) && c.market.length ? c : null;
  } catch {
    return null;
  }
}
function applyCache(c) {
  state.market = c.market;
  state.global = c.global;
  state.usdPln = c.usdPln || state.usdPln;
  state.updatedAt = c.t;
  state.source = 'cache';
}

/* ---------- Pobieranie kursów ---------- */
function neededCoinIds() {
  const ids = new Set(state.data.transactions.map((t) => t.coinId));
  state.data.orders.forEach((o) => ids.add(o.coinId));
  state.data.alerts.forEach((a) => ids.add(a.coinId));
  state.data.watchlist.forEach((id) => ids.add(id));
  state.data.wallets.forEach((w) => NETWORKS[w.network] && ids.add(NETWORKS[w.network].coinId));
  return ids;
}

let loading = false;
async function loadMarket() {
  if (loading) return;
  loading = true;
  $('#refresh').classList.add('spin');
  try {
    const qs = 'sparkline=true&price_change_percentage=24h,7d';
    const [coins, fx, global] = await Promise.all([
      getJSON(`${API}/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&${qs}`),
      getJSON(`${API}/simple/price?ids=tether&vs_currencies=usd,pln`).catch(() => null),
      getJSON(`${API}/global`).catch(() => null),
    ]);
    const have = new Set(coins.map((c) => c.id));
    const missing = [...neededCoinIds()].filter((id) => !have.has(id));
    if (missing.length) {
      const extra = await getJSON(`${API}/coins/markets?vs_currency=usd&ids=${missing.map(encodeURIComponent).join(',')}&${qs}`).catch(() => []);
      coins.push(...extra);
    }
    if (fx?.tether?.usd && fx.tether.pln) state.usdPln = fx.tether.pln / fx.tether.usd;
    if (global?.data) state.global = global.data;
    state.market = coins;
    state.source = 'live';
    state.updatedAt = Date.now();
    saveCache();
  } catch (err) {
    console.warn('CoinGecko niedostępne:', err);
    const cache = loadCache();
    if (state.source === 'live' || state.source === 'cache') {
      state.source = 'cache'; // zostają ostatnie znane kursy
    } else if (cache) {
      applyCache(cache);
    } else {
      state.market = demoMarket();
      state.global = demoGlobal(state.market);
      state.source = 'demo';
      state.updatedAt = Date.now();
    }
  } finally {
    loading = false;
    $('#refresh').classList.remove('spin');
  }
  state.byId = new Map(state.market.map((c) => [c.id, c]));
  updateStatus();
  onPrices();
}

function updateStatus() {
  const st = $('#status');
  const time = state.updatedAt ? new Date(state.updatedAt).toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }) : '';
  const map = {
    live: ['live', `Na żywo ${time}`, 'Aktualne dane z CoinGecko'],
    cache: ['cache', `Offline · ${time}`, 'Brak połączenia – pokazuję ostatnio zapisane kursy z ' + (state.updatedAt ? new Date(state.updatedAt).toLocaleString('pl-PL') : '?')],
    demo: ['demo', 'Tryb demo', 'Brak połączenia i brak zapisanych kursów – dane przykładowe'],
  };
  const [cls, text, title] = map[state.source] || ['', '…', ''];
  st.className = 'status ' + cls;
  st.textContent = text;
  st.title = title;
}

async function loadHistory(coin, days) {
  if (!isLive()) {
    const pts = days === 1 ? 96 : days === 7 ? 168 : days === 30 ? 180 : 365;
    const vol = days === 1 ? 0.004 : days === 365 ? 0.04 : 0.015;
    const series = demoSeries(coin.id + days, coin.current_price, pts, vol);
    const step = (days * 86400000) / pts;
    const now = Date.now();
    return { prices: series.map((p, i) => [now - (pts - 1 - i) * step, p]), demo: true };
  }
  const data = await getJSON(`${API}/coins/${encodeURIComponent(coin.id)}/market_chart?vs_currency=usd&days=${days}`);
  return { prices: data.prices, demo: false };
}

/* ---------- Wspólny wykres liniowy (SVG) ---------- */
function drawLineChart(svg, tip, points, { days = 7, W = 640, H = 260 } = {}) {
  const P = 8;
  if (!points || points.length < 2) {
    svg.innerHTML = '';
    return;
  }
  const vals = points.map((p) => p[1]);
  const min = Math.min(...vals), max = Math.max(...vals);
  const x = (i) => P + (i / (points.length - 1)) * (W - 2 * P);
  const y = (v) => P + (1 - (v - min) / (max - min || 1)) * (H - 2 * P);
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join('');
  const col = vals[vals.length - 1] >= vals[0] ? '#22c55e' : '#ef4444';
  const gid = 'g' + Math.random().toString(36).slice(2, 8);
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.innerHTML = `
    <defs><linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${col}" stop-opacity=".35"/><stop offset="1" stop-color="${col}" stop-opacity="0"/>
    </linearGradient></defs>
    <path d="${line}L${x(points.length - 1)},${H}L${x(0)},${H}Z" fill="url(#${gid})"/>
    <path d="${line}" fill="none" stroke="${col}" stroke-width="2" vector-effect="non-scaling-stroke"/>
    <line class="cursor" x1="0" x2="0" y1="0" y2="${H}" stroke="#8a94ab" stroke-dasharray="3 3" vector-effect="non-scaling-stroke" visibility="hidden"/>
    <rect class="hover" width="${W}" height="${H}" fill="transparent"/>`;
  const cursor = svg.querySelector('.cursor');
  const hover = svg.querySelector('.hover');
  const move = (clientX) => {
    const rect = svg.getBoundingClientRect();
    const rel = (clientX - rect.left) / rect.width;
    const i = Math.max(0, Math.min(points.length - 1, Math.round(((rel * W - P) / (W - 2 * P)) * (points.length - 1))));
    const [t, v] = points[i];
    cursor.setAttribute('x1', x(i));
    cursor.setAttribute('x2', x(i));
    cursor.setAttribute('visibility', 'visible');
    const d = new Date(t);
    const when = days <= 1 ? d.toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' })
      : days <= 30 ? d.toLocaleString('pl-PL', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
        : d.toLocaleDateString('pl-PL');
    tip.innerHTML = `<b>${esc(fmtMoney(v))}</b><br>${esc(when)}`;
    tip.hidden = false;
    const px = (x(i) / W) * rect.width;
    tip.style.left = Math.min(rect.width - tip.offsetWidth, Math.max(0, px - tip.offsetWidth / 2)) + 'px';
  };
  const leave = () => { tip.hidden = true; cursor.setAttribute('visibility', 'hidden'); };
  hover.addEventListener('mousemove', (e) => move(e.clientX));
  hover.addEventListener('touchmove', (e) => { move(e.touches[0].clientX); e.preventDefault(); }, { passive: false });
  hover.addEventListener('mouseleave', leave);
  hover.addEventListener('touchend', leave);
}

function sparkSVG(prices, w = 120, h = 32) {
  if (!prices?.length) return '';
  const min = Math.min(...prices), max = Math.max(...prices);
  const step = Math.max(1, Math.floor(prices.length / 60));
  const pts = prices.filter((_, i) => i % step === 0);
  const d = pts.map((p, i) => `${((i / (pts.length - 1)) * w).toFixed(1)},${(h - ((p - min) / (max - min || 1)) * h).toFixed(1)}`).join(' ');
  const col = prices[prices.length - 1] >= prices[0] ? 'var(--up)' : 'var(--down)';
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><polyline fill="none" stroke="${col}" stroke-width="1.5" points="${d}"/></svg>`;
}

function coinOptions(selected) {
  return state.market.map((c) => `<option value="${esc(c.id)}"${c.id === selected ? ' selected' : ''}>${esc(c.name)} (${esc(c.symbol.toUpperCase())})</option>`).join('');
}
