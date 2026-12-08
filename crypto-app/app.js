'use strict';

/* =========================================================
 * KryptoPortfel – śledzenie portfela kryptowalut
 * Ceny pobierane z CoinGecko (bez klucza API). Gdy API jest
 * niedostępne, aplikacja przechodzi w tryb demo.
 * Wszystkie kwoty przechowywane są wewnętrznie w USD.
 * ========================================================= */

const API = 'https://api.coingecko.com/api/v3';
const REFRESH_MS = 60_000;
const STORE_KEY = 'kryptoportfel.v1';
const COLORS = ['#6c8cff', '#22c55e', '#f59e0b', '#ef4444', '#a855f7', '#06b6d4', '#ec4899', '#84cc16', '#f97316', '#64748b'];

/* ---------- Stan ---------- */
const state = {
  data: loadData(),
  market: [],          // lista monet z rynku (ceny w USD)
  byId: new Map(),
  usdPln: 3.7,         // kurs USD→PLN (aktualizowany z API)
  demo: false,
  dialogCoin: null,
  dialogDays: 7,
};

function loadData() {
  const empty = { transactions: [], watchlist: ['bitcoin', 'ethereum'], alerts: [], currency: 'usd' };
  try {
    const raw = JSON.parse(localStorage.getItem(STORE_KEY));
    return raw ? { ...empty, ...raw } : empty;
  } catch {
    return empty;
  }
}
function saveData() {
  localStorage.setItem(STORE_KEY, JSON.stringify(state.data));
}

/* ---------- Pomocnicze ---------- */
const $ = (sel) => document.querySelector(sel);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);

const rate = () => (state.data.currency === 'pln' ? state.usdPln : 1);
const toDisp = (usd) => usd * rate();
const fromDisp = (v) => v / rate();

function fmtMoney(usd, opts = {}) {
  if (usd == null || isNaN(usd)) return '–';
  const v = toDisp(usd);
  const abs = Math.abs(v);
  const digits = opts.digits ?? (abs >= 1000 ? 0 : abs >= 1 ? 2 : abs >= 0.01 ? 4 : 8);
  return new Intl.NumberFormat('pl-PL', {
    style: 'currency', currency: state.data.currency.toUpperCase(),
    minimumFractionDigits: Math.min(digits, 2), maximumFractionDigits: digits,
  }).format(v);
}
function fmtCompact(usd) {
  return new Intl.NumberFormat('pl-PL', {
    style: 'currency', currency: state.data.currency.toUpperCase(), notation: 'compact', maximumFractionDigits: 2,
  }).format(toDisp(usd));
}
const fmtNum = (n, max = 8) => new Intl.NumberFormat('pl-PL', { maximumFractionDigits: max }).format(n);
function fmtPct(p) {
  if (p == null || isNaN(p)) return '<span>–</span>';
  const cls = p >= 0 ? 'up' : 'down';
  return `<span class="${cls}">${p >= 0 ? '+' : ''}${p.toFixed(2)}%</span>`;
}
function signedMoney(usd) {
  const cls = usd >= 0 ? 'up' : 'down';
  return `<span class="${cls}">${usd >= 0 ? "+" : ""}${fmtMoney(usd, { digits: 2 })}</span>`;
}
function coinCell(c) {
  const img = c.image
    ? `<img src="${esc(c.image)}" alt="" loading="lazy">`
    : `<span class="ph">${esc(c.symbol.slice(0, 3).toUpperCase())}</span>`;
  return `<div class="coin">${img}<div><div>${esc(c.name)}</div><div class="sym">${esc(c.symbol)}</div></div></div>`;
}
function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), 5000);
}

async function getJSON(url) {
  const res = await fetch(url, { headers: { accept: 'application/json' } });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

/* ---------- Tryb demo ---------- */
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
  // stabilne monety praktycznie się nie ruszają
  if (base === 1) vol = 0.001;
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

/* ---------- Pobieranie danych ---------- */
async function loadMarket() {
  const btn = $('#refresh');
  btn.classList.add('spin');
  try {
    const [coins, fx] = await Promise.all([
      getJSON(`${API}/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=100&page=1&sparkline=true&price_change_percentage=24h,7d`),
      getJSON(`${API}/simple/price?ids=tether&vs_currencies=usd,pln`).catch(() => null),
    ]);
    // dołącz monety z portfela, których nie ma w top 100
    const ids = new Set(coins.map((c) => c.id));
    const missing = [...new Set(state.data.transactions.map((t) => t.coinId))].filter((id) => !ids.has(id));
    if (missing.length) {
      const extra = await getJSON(`${API}/coins/markets?vs_currency=usd&ids=${missing.map(encodeURIComponent).join(',')}&sparkline=true&price_change_percentage=24h,7d`).catch(() => []);
      coins.push(...extra);
    }
    if (fx?.tether?.usd && fx.tether.pln) state.usdPln = fx.tether.pln / fx.tether.usd;
    state.market = coins;
    state.demo = false;
  } catch (err) {
    console.warn('CoinGecko niedostępne, tryb demo:', err);
    state.market = demoMarket();
    state.demo = true;
  } finally {
    btn.classList.remove('spin');
  }
  state.byId = new Map(state.market.map((c) => [c.id, c]));
  const st = $('#status');
  st.className = 'status ' + (state.demo ? 'demo' : 'live');
  st.textContent = state.demo ? 'Tryb demo' : 'Na żywo ' + new Date().toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' });
  st.title = state.demo ? 'Brak połączenia z CoinGecko – wyświetlane są dane przykładowe' : 'Dane z CoinGecko';
  renderAll();
  checkAlerts();
}

async function loadHistory(coin, days) {
  if (state.demo) {
    const pts = days === 1 ? 96 : days === 7 ? 168 : days === 30 ? 180 : 365;
    const vol = days === 1 ? 0.004 : days === 365 ? 0.04 : 0.015;
    const series = demoSeries(coin.id + days, coin.current_price, pts, vol);
    const step = (days * 86400000) / pts;
    const now = Date.now();
    return series.map((p, i) => [now - (pts - 1 - i) * step, p]);
  }
  const data = await getJSON(`${API}/coins/${encodeURIComponent(coin.id)}/market_chart?vs_currency=usd&days=${days}`);
  return data.prices;
}

/* ---------- Portfel (średni koszt) ---------- */
function computeHoldings() {
  const txs = [...state.data.transactions].sort((a, b) => a.date.localeCompare(b.date) || a.created - b.created);
  const map = new Map();
  let realized = 0;
  for (const t of txs) {
    const h = map.get(t.coinId) || { coinId: t.coinId, qty: 0, cost: 0, realized: 0 };
    if (t.type === 'buy') {
      h.qty += t.amount;
      h.cost += t.amount * t.priceUsd + t.feeUsd;
    } else {
      const avg = h.qty > 0 ? h.cost / h.qty : 0;
      const amt = Math.min(t.amount, h.qty);
      const pnl = amt * t.priceUsd - t.feeUsd - amt * avg;
      h.realized += pnl;
      realized += pnl;
      h.cost -= amt * avg;
      h.qty -= amt;
      if (h.qty < 1e-12) { h.qty = 0; h.cost = 0; }
    }
    map.set(t.coinId, h);
  }
  const holdings = [];
  for (const h of map.values()) {
    if (h.qty <= 0) continue;
    const coin = state.byId.get(h.coinId);
    const price = coin?.current_price ?? null;
    const value = price != null ? h.qty * price : null;
    holdings.push({
      ...h, coin, price, value,
      avg: h.cost / h.qty,
      pnl: value != null ? value - h.cost : null,
      pnlPct: value != null && h.cost > 0 ? (value / h.cost - 1) * 100 : null,
      change24: coin?.price_change_percentage_24h_in_currency ?? 0,
    });
  }
  holdings.sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
  return { holdings, realized };
}
function qtyOf(coinId, excludeId) {
  return state.data.transactions
    .filter((t) => t.coinId === coinId && t.id !== excludeId)
    .reduce((q, t) => q + (t.type === 'buy' ? t.amount : -t.amount), 0);
}

/* ---------- Renderowanie ---------- */
function renderAll() {
  document.querySelectorAll('.cur-label').forEach((el) => (el.textContent = state.data.currency.toUpperCase()));
  renderDashboard();
  renderMarket();
  renderCoinSelects();
  renderTransactions();
  renderAlerts();
  updateTxTotal();
}

function renderDashboard() {
  const { holdings, realized } = computeHoldings();
  const value = holdings.reduce((s, h) => s + (h.value ?? 0), 0);
  const invested = holdings.reduce((s, h) => s + h.cost, 0);
  const unreal = value - invested;
  const prevValue = holdings.reduce((s, h) => s + (h.value ?? 0) / (1 + h.change24 / 100), 0);
  const d24 = value - prevValue;

  $('#k-value').textContent = fmtMoney(value, { digits: 2 });
  $('#k-24h').innerHTML = holdings.length ? `24h: ${signedMoney(d24)} (${fmtPct(prevValue ? (d24 / prevValue) * 100 : 0)})` : '';
  $('#k-invested').textContent = fmtMoney(invested, { digits: 2 });
  $('#k-unreal').innerHTML = signedMoney(unreal);
  $('#k-unreal-pct').innerHTML = invested ? fmtPct((unreal / invested) * 100) : '';
  $('#k-real').innerHTML = signedMoney(realized);

  $('#holdings').innerHTML = holdings.map((h) => {
    const c = h.coin || { name: h.coinId, symbol: '?', image: null };
    return `<tr class="clickable" data-coin="${esc(h.coinId)}">
      <td>${coinCell(c)}</td>
      <td class="r">${fmtNum(h.qty)}</td>
      <td class="r">${fmtMoney(h.avg)}</td>
      <td class="r">${fmtMoney(h.price)}<div>${fmtPct(h.change24)}</div></td>
      <td class="r">${fmtMoney(h.value, { digits: 2 })}</td>
      <td class="r">${h.pnl != null ? signedMoney(h.pnl) : '–'}<div>${fmtPct(h.pnlPct)}</div></td>
    </tr>`;
  }).join('');
  $('#holdings-empty').hidden = holdings.length > 0;
  renderDonut(holdings, value);
}

function renderDonut(holdings, total) {
  const svg = $('#donut');
  const legend = $('#legend');
  if (!total) {
    svg.innerHTML = `<circle cx="100" cy="100" r="70" fill="none" stroke="#232c42" stroke-width="26"/>
      <text x="100" y="105" text-anchor="middle" fill="#8a94ab" font-size="13">Brak danych</text>`;
    legend.innerHTML = '';
    return;
  }
  // max 7 pozycji + "Inne"
  let slices = holdings.map((h) => ({ label: h.coin?.symbol?.toUpperCase() || h.coinId, value: h.value ?? 0 }));
  if (slices.length > 8) {
    const rest = slices.slice(7).reduce((s, x) => s + x.value, 0);
    slices = [...slices.slice(0, 7), { label: 'Inne', value: rest }];
  }
  const R = 70, C = 2 * Math.PI * R;
  let offset = 0;
  svg.innerHTML = slices.map((s, i) => {
    const len = (s.value / total) * C;
    const el = `<circle cx="100" cy="100" r="${R}" fill="none" stroke="${COLORS[i % COLORS.length]}" stroke-width="26"
      stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-offset}" transform="rotate(-90 100 100)"/>`;
    offset += len;
    return el;
  }).join('') + `<text x="100" y="96" text-anchor="middle" fill="#8a94ab" font-size="11">Razem</text>
    <text x="100" y="114" text-anchor="middle" fill="#e6eaf2" font-size="14" font-weight="700">${esc(fmtCompact(total))}</text>`;
  legend.innerHTML = slices.map((s, i) => `<li><span class="dot" style="background:${COLORS[i % COLORS.length]}"></span>${esc(s.label)}
    <span class="pct">${((s.value / total) * 100).toFixed(1)}%</span></li>`).join('');
}

function sparkSVG(prices) {
  if (!prices?.length) return '';
  const w = 120, h = 32;
  const min = Math.min(...prices), max = Math.max(...prices);
  const step = Math.max(1, Math.floor(prices.length / 60));
  const pts = prices.filter((_, i) => i % step === 0);
  const d = pts.map((p, i) => `${((i / (pts.length - 1)) * w).toFixed(1)},${(h - ((p - min) / (max - min || 1)) * h).toFixed(1)}`).join(' ');
  const col = prices[prices.length - 1] >= prices[0] ? 'var(--up)' : 'var(--down)';
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><polyline fill="none" stroke="${col}" stroke-width="1.5" points="${d}"/></svg>`;
}

function renderMarket() {
  const q = $('#search').value.trim().toLowerCase();
  const onlyWatch = $('#only-watch').checked;
  const watch = new Set(state.data.watchlist);
  const rows = state.market
    .filter((c) => !q || c.name.toLowerCase().includes(q) || c.symbol.toLowerCase().includes(q))
    .filter((c) => !onlyWatch || watch.has(c.id));
  $('#market').innerHTML = rows.map((c) => `<tr class="clickable" data-coin="${esc(c.id)}">
      <td><button class="star ${watch.has(c.id) ? 'on' : ''}" data-star="${esc(c.id)}" title="Obserwuj">${watch.has(c.id) ? '★' : '☆'}</button></td>
      <td>${c.market_cap_rank ?? '–'}</td>
      <td>${coinCell(c)}</td>
      <td class="r">${fmtMoney(c.current_price)}</td>
      <td class="r">${fmtPct(c.price_change_percentage_24h_in_currency)}</td>
      <td class="r">${fmtPct(c.price_change_percentage_7d_in_currency)}</td>
      <td class="r hide-sm">${c.market_cap ? fmtCompact(c.market_cap) : '–'}</td>
      <td class="hide-sm">${sparkSVG(c.sparkline_in_7d?.price)}</td>
    </tr>`).join('') || `<tr><td colspan="8" class="empty">Brak wyników</td></tr>`;
}

function renderCoinSelects() {
  for (const sel of [$('#tx-coin'), $('#al-coin')]) {
    const cur = sel.value;
    sel.innerHTML = state.market.map((c) => `<option value="${esc(c.id)}">${esc(c.name)} (${esc(c.symbol.toUpperCase())})</option>`).join('');
    if (cur && state.byId.has(cur)) sel.value = cur;
  }
}

function renderTransactions() {
  const txs = [...state.data.transactions].sort((a, b) => b.date.localeCompare(a.date) || b.created - a.created);
  $('#tx-list').innerHTML = txs.map((t) => {
    const c = state.byId.get(t.coinId);
    const total = t.type === 'buy' ? t.amount * t.priceUsd + t.feeUsd : t.amount * t.priceUsd - t.feeUsd;
    return `<tr title="${esc(t.note || '')}">
      <td>${esc(t.date)}</td>
      <td><span class="badge ${t.type}">${t.type === 'buy' ? 'Kupno' : 'Sprzedaż'}</span></td>
      <td>${esc(c ? c.symbol.toUpperCase() : t.coinId)}</td>
      <td class="r">${fmtNum(t.amount)}</td>
      <td class="r">${fmtMoney(t.priceUsd)}</td>
      <td class="r">${fmtMoney(total, { digits: 2 })}</td>
      <td><button class="del" data-del-tx="${esc(t.id)}" title="Usuń">✕</button></td>
    </tr>`;
  }).join('');
  $('#tx-empty').hidden = txs.length > 0;
}

function renderAlerts() {
  const list = state.data.alerts;
  $('#alert-list').innerHTML = list.map((a) => {
    const c = state.byId.get(a.coinId);
    const now = c ? ` · teraz ${fmtMoney(c.current_price)}` : '';
    return `<li class="${a.fired ? 'fired' : ''}">
      <div class="grow">
        <div><b>${esc(c ? c.name : a.coinId)}</b> ${a.dir === 'above' ? 'powyżej' : 'poniżej'} ${fmtMoney(a.priceUsd)}</div>
        <div class="meta">${a.fired ? 'Zadziałał ' + esc(new Date(a.fired).toLocaleString('pl-PL')) : 'Oczekuje'}${now}</div>
      </div>
      <button class="del" data-del-alert="${esc(a.id)}" title="Usuń">✕</button>
    </li>`;
  }).join('');
  $('#alert-empty').hidden = list.length > 0;
}

/* ---------- Alerty ---------- */
function checkAlerts() {
  if (state.demo) return; // nie uruchamiaj alertów na danych przykładowych
  let changed = false;
  for (const a of state.data.alerts) {
    if (a.fired) continue;
    const c = state.byId.get(a.coinId);
    if (!c) continue;
    const hit = a.dir === 'above' ? c.current_price >= a.priceUsd : c.current_price <= a.priceUsd;
    if (!hit) continue;
    a.fired = Date.now();
    changed = true;
    const msg = `${c.name}: cena ${a.dir === 'above' ? 'powyżej' : 'poniżej'} ${fmtMoney(a.priceUsd)} (teraz ${fmtMoney(c.current_price)})`;
    toast('🔔 ' + msg);
    if ('Notification' in window && Notification.permission === 'granted') new Notification('KryptoPortfel', { body: msg });
  }
  if (changed) { saveData(); renderAlerts(); }
}

/* ---------- Szczegóły monety + wykres ---------- */
async function openCoin(id) {
  const c = state.byId.get(id);
  if (!c) return;
  state.dialogCoin = c;
  $('#dlg-title').innerHTML = coinCell(c);
  $('#dlg-price').textContent = fmtMoney(c.current_price);
  $('#dlg-change').innerHTML = fmtPct(c.price_change_percentage_24h_in_currency) + ' <small style="color:var(--muted)">24h</small>';
  $('#dlg-stats').innerHTML = [
    ['Kapitalizacja', c.market_cap ? fmtCompact(c.market_cap) : '–'],
    ['Wolumen 24h', c.total_volume ? fmtCompact(c.total_volume) : '–'],
    ['Max 24h', fmtMoney(c.high_24h)],
    ['Min 24h', fmtMoney(c.low_24h)],
    ['ATH', fmtMoney(c.ath)],
    ['Posiadasz', fmtNum(Math.max(0, qtyOf(c.id))) + ' ' + esc(c.symbol.toUpperCase())],
  ].map(([k, v]) => `<div><span>${k}</span>${v}</div>`).join('');
  updateWatchBtn();
  $('#coin-dialog').showModal();
  drawChart();
}
function updateWatchBtn() {
  const on = state.data.watchlist.includes(state.dialogCoin?.id);
  $('#dlg-watch').textContent = on ? '★ Obserwujesz' : '☆ Obserwuj';
}

async function drawChart() {
  const c = state.dialogCoin;
  const days = state.dialogDays;
  const svg = $('#chart');
  svg.innerHTML = `<text x="320" y="130" text-anchor="middle" fill="#8a94ab" font-size="14">Ładowanie…</text>`;
  document.querySelectorAll('.ranges button').forEach((b) => b.classList.toggle('active', +b.dataset.days === days));
  let prices;
  try {
    prices = await loadHistory(c, days);
  } catch (e) {
    svg.innerHTML = `<text x="320" y="130" text-anchor="middle" fill="#ef4444" font-size="14">Nie udało się pobrać wykresu (limit API?)</text>`;
    return;
  }
  if (state.dialogCoin !== c || state.dialogDays !== days) return; // zmieniono w międzyczasie
  const W = 640, H = 260, P = 8;
  const vals = prices.map((p) => p[1]);
  const min = Math.min(...vals), max = Math.max(...vals);
  const x = (i) => P + (i / (prices.length - 1)) * (W - 2 * P);
  const y = (v) => P + (1 - (v - min) / (max - min || 1)) * (H - 2 * P);
  const line = prices.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p[1]).toFixed(1)}`).join('');
  const up = vals[vals.length - 1] >= vals[0];
  const col = up ? '#22c55e' : '#ef4444';
  svg.innerHTML = `
    <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${col}" stop-opacity=".35"/><stop offset="1" stop-color="${col}" stop-opacity="0"/>
    </linearGradient></defs>
    <path d="${line}L${x(prices.length - 1)},${H}L${x(0)},${H}Z" fill="url(#g)"/>
    <path d="${line}" fill="none" stroke="${col}" stroke-width="2" vector-effect="non-scaling-stroke"/>
    <line id="cursor" x1="0" x2="0" y1="0" y2="${H}" stroke="#8a94ab" stroke-dasharray="3 3" vector-effect="non-scaling-stroke" visibility="hidden"/>
    <rect width="${W}" height="${H}" fill="transparent" id="hover"/>`;

  const tip = $('#chart-tip');
  const cursor = svg.querySelector('#cursor');
  const hover = svg.querySelector('#hover');
  hover.addEventListener('mousemove', (ev) => {
    const rect = svg.getBoundingClientRect();
    const rel = (ev.clientX - rect.left) / rect.width;
    const i = Math.max(0, Math.min(prices.length - 1, Math.round(((rel * W - P) / (W - 2 * P)) * (prices.length - 1))));
    const [t, v] = prices[i];
    cursor.setAttribute('x1', x(i)); cursor.setAttribute('x2', x(i));
    cursor.setAttribute('visibility', 'visible');
    const d = new Date(t);
    tip.innerHTML = `<b>${esc(fmtMoney(v))}</b><br>${esc(days <= 1 ? d.toLocaleTimeString('pl-PL', { hour: '2-digit', minute: '2-digit' }) : d.toLocaleDateString('pl-PL'))}`;
    tip.hidden = false;
    const px = (x(i) / W) * rect.width;
    tip.style.left = Math.min(rect.width - tip.offsetWidth, Math.max(0, px - tip.offsetWidth / 2)) + 'px';
  });
  hover.addEventListener('mouseleave', () => { tip.hidden = true; cursor.setAttribute('visibility', 'hidden'); });
}

/* ---------- Formularze ---------- */
function updateTxTotal() {
  const a = parseFloat($('#tx-amount').value) || 0;
  const p = parseFloat($('#tx-price').value) || 0;
  const f = parseFloat($('#tx-fee').value) || 0;
  const sell = document.querySelector('input[name=type]:checked').value === 'sell';
  $('#tx-total').textContent = a && p ? fmtMoney(fromDisp(sell ? a * p - f : a * p + f), { digits: 2 }) : '–';
}
function fillCurrentPrice() {
  const c = state.byId.get($('#tx-coin').value);
  if (c) $('#tx-price').value = +toDisp(c.current_price).toPrecision(8);
  updateTxTotal();
}

function bindEvents() {
  // zakładki
  document.querySelectorAll('.tab').forEach((tab) => tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((t) => t.classList.toggle('active', t === tab));
    document.querySelectorAll('.view').forEach((v) => v.classList.toggle('active', v.id === 'view-' + tab.dataset.view));
  }));

  $('#refresh').addEventListener('click', loadMarket);
  $('#currency').value = state.data.currency;
  $('#currency').addEventListener('change', (e) => {
    state.data.currency = e.target.value;
    saveData();
    renderAll();
    if ($('#coin-dialog').open) openCoin(state.dialogCoin.id);
  });

  $('#search').addEventListener('input', renderMarket);
  $('#only-watch').addEventListener('change', renderMarket);

  // kliknięcia w tabelach (delegacja)
  document.addEventListener('click', (e) => {
    const star = e.target.closest('[data-star]');
    if (star) {
      e.stopPropagation();
      toggleWatch(star.dataset.star);
      return;
    }
    const delTx = e.target.closest('[data-del-tx]');
    if (delTx) {
      const id = delTx.dataset.delTx;
      const t = state.data.transactions.find((x) => x.id === id);
      if (t?.type === 'buy' && qtyOf(t.coinId, id) < -1e-12) {
        toast('Nie można usunąć tego zakupu – późniejsze sprzedaże przekroczyłyby posiadaną ilość.');
        return;
      }
      if (!confirm('Usunąć transakcję?')) return;
      state.data.transactions = state.data.transactions.filter((x) => x.id !== id);
      saveData(); renderAll();
      return;
    }
    const delAl = e.target.closest('[data-del-alert]');
    if (delAl) {
      state.data.alerts = state.data.alerts.filter((x) => x.id !== delAl.dataset.delAlert);
      saveData(); renderAlerts();
      return;
    }
    const row = e.target.closest('tr[data-coin]');
    if (row) openCoin(row.dataset.coin);
  });

  // dialog
  $('#dlg-close').addEventListener('click', () => $('#coin-dialog').close());
  $('#coin-dialog').addEventListener('click', (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
  document.querySelectorAll('.ranges button').forEach((b) => b.addEventListener('click', () => {
    state.dialogDays = +b.dataset.days;
    drawChart();
  }));
  $('#dlg-watch').addEventListener('click', () => { toggleWatch(state.dialogCoin.id); updateWatchBtn(); });
  $('#dlg-buy').addEventListener('click', () => {
    $('#coin-dialog').close();
    document.querySelector('.tab[data-view=transactions]').click();
    $('#tx-coin').value = state.dialogCoin.id;
    fillCurrentPrice();
    $('#tx-amount').focus();
  });

  // formularz transakcji
  $('#tx-date').value = new Date().toISOString().slice(0, 10);
  $('#tx-coin').addEventListener('change', fillCurrentPrice);
  ['#tx-amount', '#tx-price', '#tx-fee'].forEach((s) => $(s).addEventListener('input', updateTxTotal));
  document.querySelectorAll('input[name=type]').forEach((r) => r.addEventListener('change', updateTxTotal));
  $('#tx-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const err = $('#tx-error');
    const type = document.querySelector('input[name=type]:checked').value;
    const coinId = $('#tx-coin').value;
    const amount = parseFloat($('#tx-amount').value);
    const price = parseFloat($('#tx-price').value);
    const fee = parseFloat($('#tx-fee').value) || 0;
    const date = $('#tx-date').value;
    const fail = (m) => { err.textContent = m; err.hidden = false; };
    if (!(amount > 0)) return fail('Podaj ilość większą od zera.');
    if (!(price >= 0)) return fail('Podaj poprawną cenę.');
    if (fee < 0) return fail('Prowizja nie może być ujemna.');
    if (date > new Date().toISOString().slice(0, 10)) return fail('Data nie może być z przyszłości.');
    if (type === 'sell') {
      const have = qtyOf(coinId);
      if (amount > have + 1e-12) return fail(`Nie masz tyle. Posiadasz: ${fmtNum(Math.max(0, have))}.`);
    }
    err.hidden = true;
    state.data.transactions.push({
      id: uid(), created: Date.now(), type, coinId, amount, date,
      priceUsd: fromDisp(price), feeUsd: fromDisp(fee), note: $('#tx-note').value.trim(),
    });
    saveData();
    $('#tx-amount').value = '';
    $('#tx-note').value = '';
    renderAll();
    toast(`Dodano: ${type === 'buy' ? 'kupno' : 'sprzedaż'} ${fmtNum(amount)} ${state.byId.get(coinId)?.symbol.toUpperCase() ?? ''}`);
  });

  // formularz alertów
  $('#al-coin').addEventListener('change', () => {
    const c = state.byId.get($('#al-coin').value);
    if (c) $('#al-price').placeholder = 'teraz ' + toDisp(c.current_price).toPrecision(6);
  });
  $('#alert-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const price = parseFloat($('#al-price').value);
    if (!(price > 0)) return;
    state.data.alerts.push({ id: uid(), coinId: $('#al-coin').value, dir: $('#al-dir').value, priceUsd: fromDisp(price), fired: null });
    saveData();
    $('#al-price').value = '';
    renderAlerts();
    if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission();
    checkAlerts();
  });

  // eksport / import
  $('#export').addEventListener('click', () => {
    const blob = new Blob([JSON.stringify(state.data, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `kryptoportfel-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $('#import').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const data = JSON.parse(await file.text());
      if (!Array.isArray(data.transactions)) throw new Error('Brak listy transakcji');
      const valid = data.transactions.every((t) => ['buy', 'sell'].includes(t.type) && typeof t.coinId === 'string'
        && Number.isFinite(t.amount) && Number.isFinite(t.priceUsd) && /^\d{4}-\d{2}-\d{2}$/.test(t.date));
      if (!valid) throw new Error('Niepoprawny format transakcji');
      if (!confirm(`Zaimportować ${data.transactions.length} transakcji? Obecne dane zostaną zastąpione.`)) return;
      data.transactions.forEach((t) => { t.feeUsd = Number(t.feeUsd) || 0; t.id ||= uid(); t.created ||= Date.now(); });
      state.data = { ...loadData(), ...data, alerts: Array.isArray(data.alerts) ? data.alerts : [], watchlist: Array.isArray(data.watchlist) ? data.watchlist : [] };
      saveData();
      $('#currency').value = state.data.currency;
      loadMarket();
      toast('Zaimportowano dane.');
    } catch (ex) {
      toast('Błąd importu: ' + ex.message);
    } finally {
      e.target.value = '';
    }
  });
}

function toggleWatch(id) {
  const w = state.data.watchlist;
  const i = w.indexOf(id);
  if (i >= 0) w.splice(i, 1); else w.push(id);
  saveData();
  renderMarket();
}

/* ---------- Start ---------- */
bindEvents();
loadMarket().then(fillCurrentPrice);
setInterval(() => { if (!document.hidden) loadMarket(); }, REFRESH_MS);
