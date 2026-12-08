'use strict';

/* =========================================================
 * Portfel (transakcje ręczne + adresy on-chain), rynek,
 * transakcje, alerty, historia wartości
 * ========================================================= */

/* ---------- Obliczenia (metoda średniego kosztu) ---------- */
function avgCostLedger(entries) {
  // entries: {coinId, side:'buy'|'sell', amount, priceUsd, feeUsd, sortKey}
  const map = new Map();
  let realized = 0;
  for (const e of entries) {
    const h = map.get(e.coinId) || { coinId: e.coinId, qty: 0, cost: 0, realized: 0 };
    if (e.side === 'buy') {
      h.qty += e.amount;
      h.cost += e.amount * e.priceUsd + e.feeUsd;
    } else {
      const avg = h.qty > 0 ? h.cost / h.qty : 0;
      const amt = Math.min(e.amount, h.qty);
      const pnl = amt * e.priceUsd - e.feeUsd - amt * avg;
      h.realized += pnl;
      realized += pnl;
      h.cost -= amt * avg;
      h.qty -= amt;
      if (h.qty < 1e-12) { h.qty = 0; h.cost = 0; }
    }
    map.set(e.coinId, h);
  }
  return { map, realized };
}

function computeTxHoldings() {
  const entries = [...state.data.transactions]
    .sort((a, b) => a.date.localeCompare(b.date) || a.created - b.created)
    .map((t) => ({ coinId: t.coinId, side: t.type, amount: t.amount, priceUsd: t.priceUsd, feeUsd: t.feeUsd || 0 }));
  return avgCostLedger(entries);
}

function computePortfolio() {
  const { map, realized } = computeTxHoldings();
  const rows = new Map();
  for (const h of map.values()) {
    if (h.qty > 0) rows.set(h.coinId, { coinId: h.coinId, txQty: h.qty, cost: h.cost, walletQty: 0 });
  }
  for (const w of state.data.wallets) {
    const net = NETWORKS[w.network];
    if (!net || w.include === false || !(w.balance > 0)) continue;
    const r = rows.get(net.coinId) || { coinId: net.coinId, txQty: 0, cost: 0, walletQty: 0 };
    r.walletQty += w.balance;
    rows.set(net.coinId, r);
  }
  for (const h of ownHoldings()) {
    const r = rows.get(h.coinId) || { coinId: h.coinId, txQty: 0, cost: 0, walletQty: 0 };
    r.walletQty += h.qty;
    rows.set(h.coinId, r);
  }
  const list = [...rows.values()].map((r) => {
    const coin = state.byId.get(r.coinId);
    const price = coin?.current_price ?? null;
    const qty = r.txQty + r.walletQty;
    const value = price != null ? qty * price : null;
    const txValue = price != null ? r.txQty * price : null;
    return {
      ...r, coin, price, qty, value,
      avg: r.txQty > 0 ? r.cost / r.txQty : null,
      pnl: r.txQty > 0 && txValue != null ? txValue - r.cost : null,
      pnlPct: r.txQty > 0 && txValue != null && r.cost > 0 ? (txValue / r.cost - 1) * 100 : null,
      change24: coin?.price_change_percentage_24h_in_currency ?? 0,
    };
  }).sort((a, b) => (b.value ?? 0) - (a.value ?? 0));

  const value = list.reduce((s, h) => s + (h.value ?? 0), 0);
  const invested = list.reduce((s, h) => s + h.cost, 0);
  const unreal = list.reduce((s, h) => s + (h.pnl ?? 0), 0);
  const prev = list.reduce((s, h) => s + (h.value ?? 0) / (1 + h.change24 / 100), 0);
  return { list, value, invested, unreal, realized, d24: value - prev, d24pct: prev ? ((value - prev) / prev) * 100 : 0 };
}

function qtyOf(coinId, excludeId) {
  return state.data.transactions
    .filter((t) => t.coinId === coinId && t.id !== excludeId)
    .reduce((q, t) => q + (t.type === 'buy' ? t.amount : -t.amount), 0);
}

/* ---------- Historia wartości ---------- */
function recordSnapshot() {
  if (!isLive()) return;
  const pf = computePortfolio();
  const tr = computeTrade();
  const snaps = state.data.snapshots;
  const snap = { t: Date.now(), v: +pf.value.toFixed(2), e: +tr.equity.toFixed(2) };
  const last = snaps[snaps.length - 1];
  // najwyżej jeden punkt na 30 minut – w tym oknie aktualizujemy ostatni punkt
  if (last && snap.t - last.t < 30 * 60_000) Object.assign(last, { v: snap.v, e: snap.e });
  else snaps.push(snap);
  if (snaps.length > 3000) snaps.splice(0, snaps.length - 3000);
  saveData();
}

let pfRange = 30;
let pfSeries = 'v';
function renderValueChart() {
  const from = pfRange ? Date.now() - pfRange * 86400000 : 0;
  const pts = state.data.snapshots.filter((s) => s.t >= from).map((s) => [s.t, s[pfSeries] ?? 0]);
  // dołóż bieżący punkt
  if (state.market.length) {
    const now = pfSeries === 'v' ? computePortfolio().value : computeTrade().equity;
    pts.push([Date.now(), now]);
  }
  const enough = pts.length >= 3 && pts.some((p) => p[1] > 0);
  $('#pf-chart-empty').hidden = enough;
  $('#pf-chart-box').hidden = !enough;
  $$('#pf-ranges button').forEach((b) => b.classList.toggle('active', +b.dataset.days === pfRange));
  $$('#pf-series button').forEach((b) => b.classList.toggle('active', b.dataset.series === pfSeries));
  if (enough) {
    const first = pts[0][1], last = pts[pts.length - 1][1];
    $('#pf-chart-change').innerHTML = `${signedMoney(last - first)} ${first ? fmtPct(((last - first) / first) * 100) : ''}`;
    drawLineChart($('#pf-chart'), $('#pf-tip'), pts, { days: pfRange || 365, H: 200 });
  } else {
    $('#pf-chart-change').innerHTML = '';
  }
}

/* ---------- Przegląd portfela ---------- */
function renderDashboard() {
  const pf = computePortfolio();
  $('#k-value').textContent = fmtMoney(pf.value, { digits: 2 });
  $('#k-24h').innerHTML = pf.list.length ? `24h: ${signedMoney(pf.d24)} (${fmtPct(pf.d24pct)})` : '';
  $('#k-invested').textContent = fmtMoney(pf.invested, { digits: 2 });
  $('#k-unreal').innerHTML = signedMoney(pf.unreal);
  $('#k-unreal-pct').innerHTML = pf.invested ? fmtPct((pf.unreal / pf.invested) * 100) : '';
  $('#k-real').innerHTML = signedMoney(pf.realized);

  $('#holdings').innerHTML = pf.list.map((h) => {
    const c = h.coin || { name: h.coinId, symbol: '?', image: null };
    const parts = h.walletQty > 0 && h.txQty > 0
      ? `<div class="muted small">portfele: ${fmtNum(h.walletQty)}</div>`
      : h.walletQty > 0 ? '<div class="muted small">z adresów</div>' : '';
    return `<tr class="clickable" data-coin="${esc(h.coinId)}">
      <td>${coinCell(c)}</td>
      <td class="r">${fmtNum(h.qty)}${parts}</td>
      <td class="r hide-sm">${fmtMoney(h.avg)}</td>
      <td class="r">${fmtMoney(h.price)}<div>${fmtPct(h.change24)}</div></td>
      <td class="r">${fmtMoney(h.value, { digits: 2 })}</td>
      <td class="r">${h.pnl != null ? signedMoney(h.pnl) : '–'}<div>${fmtPct(h.pnlPct)}</div></td>
    </tr>`;
  }).join('');
  $('#holdings-empty').hidden = pf.list.length > 0;
  renderDonut(pf.list, pf.value);
  renderValueChart();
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

/* ---------- Rynek ---------- */
function renderMarket() {
  const g = state.global;
  $('#g-cap').textContent = g ? fmtCompact(g.total_market_cap?.usd) : '–';
  $('#g-cap-ch').innerHTML = g ? fmtPct(g.market_cap_change_percentage_24h_usd) : '';
  $('#g-vol').textContent = g ? fmtCompact(g.total_volume?.usd) : '–';
  $('#g-btc').textContent = g?.market_cap_percentage?.btc != null ? g.market_cap_percentage.btc.toFixed(1) + '%' : '–';
  $('#g-pln').textContent = new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 4 }).format(state.usdPln) + ' zł';

  const ranked = state.market.filter((c) => c.price_change_percentage_24h_in_currency != null && (c.market_cap_rank ?? 999) <= 100);
  const sorted = [...ranked].sort((a, b) => b.price_change_percentage_24h_in_currency - a.price_change_percentage_24h_in_currency);
  const chip = (c) => `<button class="chip" data-coin="${esc(c.id)}">${esc(c.symbol.toUpperCase())} ${fmtPct(c.price_change_percentage_24h_in_currency)}</button>`;
  $('#gainers').innerHTML = sorted.slice(0, 5).map(chip).join('');
  $('#losers').innerHTML = sorted.slice(Math.max(5, sorted.length - 5)).reverse().map(chip).join('');

  const q = $('#search').value.trim().toLowerCase();
  const onlyWatch = $('#only-watch').checked;
  const watch = new Set(state.data.watchlist);
  const rows = state.market
    .filter((c) => !q || c.name.toLowerCase().includes(q) || c.symbol.toLowerCase().includes(q))
    .filter((c) => !onlyWatch || watch.has(c.id));
  $('#market').innerHTML = rows.map((c) => `<tr class="clickable" data-coin="${esc(c.id)}">
      <td><button class="star ${watch.has(c.id) ? 'on' : ''}" data-star="${esc(c.id)}" title="Obserwuj">${watch.has(c.id) ? '★' : '☆'}</button></td>
      <td class="hide-sm">${c.market_cap_rank ?? '–'}</td>
      <td>${coinCell(c)}</td>
      <td class="r">${fmtMoney(c.current_price)}</td>
      <td class="r">${fmtPct(c.price_change_percentage_24h_in_currency)}</td>
      <td class="r hide-sm">${fmtPct(c.price_change_percentage_7d_in_currency)}</td>
      <td class="r hide-sm">${c.market_cap ? fmtCompact(c.market_cap) : '–'}</td>
      <td class="hide-sm">${sparkSVG(c.sparkline_in_7d?.price)}</td>
    </tr>`).join('') || `<tr><td colspan="8" class="empty">${onlyWatch ? 'Nie obserwujesz jeszcze żadnej monety – kliknij ☆ przy nazwie.' : 'Brak wyników'}</td></tr>`;
}

function toggleWatch(id) {
  const w = state.data.watchlist;
  const i = w.indexOf(id);
  if (i >= 0) w.splice(i, 1); else w.push(id);
  saveData();
  renderMarket();
}

/* ---------- Transakcje ręczne ---------- */
function renderTransactions() {
  const sel = $('#tx-coin');
  const cur = sel.value;
  sel.innerHTML = coinOptions(cur);
  const txs = [...state.data.transactions].sort((a, b) => b.date.localeCompare(a.date) || b.created - a.created);
  $('#tx-list').innerHTML = txs.map((t) => {
    const total = t.type === 'buy' ? t.amount * t.priceUsd + (t.feeUsd || 0) : t.amount * t.priceUsd - (t.feeUsd || 0);
    return `<tr title="${esc(t.note || '')}">
      <td>${esc(t.date)}</td>
      <td><span class="badge ${t.type}">${t.type === 'buy' ? 'Kupno' : 'Sprzedaż'}</span></td>
      <td>${esc(coinSym(t.coinId))}</td>
      <td class="r">${fmtNum(t.amount)}</td>
      <td class="r hide-sm">${fmtMoney(t.priceUsd)}</td>
      <td class="r">${fmtMoney(total, { digits: 2 })}</td>
      <td><button class="del" data-del-tx="${esc(t.id)}" title="Usuń">✕</button></td>
    </tr>`;
  }).join('');
  $('#tx-empty').hidden = txs.length > 0;
  updateTxTotal();
}
function updateTxTotal() {
  const a = parseFloat($('#tx-amount').value) || 0;
  const p = parseFloat($('#tx-price').value) || 0;
  const f = parseFloat($('#tx-fee').value) || 0;
  const sell = document.querySelector('input[name=txtype]:checked').value === 'sell';
  $('#tx-total').textContent = a && p ? fmtMoney(fromDisp(sell ? a * p - f : a * p + f), { digits: 2 }) : '–';
}
function fillCurrentPrice() {
  const c = state.byId.get($('#tx-coin').value);
  if (c) $('#tx-price').value = +toDisp(c.current_price).toPrecision(8);
  updateTxTotal();
}

function bindTransactions() {
  $('#tx-date').value = today();
  $('#tx-date').max = today();
  $('#tx-coin').addEventListener('change', fillCurrentPrice);
  ['#tx-amount', '#tx-price', '#tx-fee'].forEach((s) => $(s).addEventListener('input', updateTxTotal));
  $$('input[name=txtype]').forEach((r) => r.addEventListener('change', updateTxTotal));
  $('#tx-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const err = $('#tx-error');
    const type = document.querySelector('input[name=txtype]:checked').value;
    const coinId = $('#tx-coin').value;
    const amount = parseFloat($('#tx-amount').value);
    const price = parseFloat($('#tx-price').value);
    const fee = parseFloat($('#tx-fee').value) || 0;
    const date = $('#tx-date').value;
    const fail = (m) => { err.textContent = m; err.hidden = false; };
    if (!coinId) return fail('Wybierz monetę.');
    if (!(amount > 0)) return fail('Podaj ilość większą od zera.');
    if (!(price >= 0)) return fail('Podaj poprawną cenę.');
    if (fee < 0) return fail('Prowizja nie może być ujemna.');
    if (!date || date > today()) return fail('Podaj datę (nie z przyszłości).');
    if (type === 'sell' && amount > qtyOf(coinId) + 1e-12) {
      return fail(`Nie masz tyle. Posiadasz: ${fmtNum(Math.max(0, qtyOf(coinId)))}.`);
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
    toast(`Dodano: ${type === 'buy' ? 'kupno' : 'sprzedaż'} ${fmtNum(amount)} ${coinSym(coinId)}`);
  });
}
function deleteTransaction(id) {
  const t = state.data.transactions.find((x) => x.id === id);
  if (!t) return;
  if (t.type === 'buy' && qtyOf(t.coinId, id) < -1e-12) {
    toast('Nie można usunąć tego zakupu – późniejsze sprzedaże przekroczyłyby posiadaną ilość.');
    return;
  }
  if (!confirm('Usunąć transakcję?')) return;
  state.data.transactions = state.data.transactions.filter((x) => x.id !== id);
  saveData();
  renderAll();
}

/* ---------- Alerty ---------- */
function renderAlerts() {
  const sel = $('#al-coin');
  sel.innerHTML = coinOptions(sel.value);
  const list = state.data.alerts;
  $('#alert-list').innerHTML = list.map((a) => {
    const c = state.byId.get(a.coinId);
    const now = c ? ` · teraz ${fmtMoney(c.current_price)}` : '';
    return `<li class="${a.fired ? 'fired' : ''}">
      <div class="grow">
        <div><b>${esc(coinName(a.coinId))}</b> ${a.dir === 'above' ? 'powyżej' : 'poniżej'} ${fmtMoney(a.priceUsd)}</div>
        <div class="meta">${a.fired ? 'Zadziałał ' + esc(new Date(a.fired).toLocaleString('pl-PL')) : 'Oczekuje'}${now}</div>
      </div>
      <button class="del" data-del-alert="${esc(a.id)}" title="Usuń">✕</button>
    </li>`;
  }).join('');
  $('#alert-empty').hidden = list.length > 0;
}
function checkAlerts() {
  if (!isLive()) return;
  let changed = false;
  for (const a of state.data.alerts) {
    if (a.fired) continue;
    const c = state.byId.get(a.coinId);
    if (!c) continue;
    const hit = a.dir === 'above' ? c.current_price >= a.priceUsd : c.current_price <= a.priceUsd;
    if (!hit) continue;
    a.fired = Date.now();
    changed = true;
    notify(`${c.name}: cena ${a.dir === 'above' ? 'powyżej' : 'poniżej'} ${fmtMoney(a.priceUsd)} (teraz ${fmtMoney(c.current_price)})`);
  }
  if (changed) saveData();
}
function bindAlerts() {
  $('#al-coin').addEventListener('change', () => {
    const c = state.byId.get($('#al-coin').value);
    if (c) $('#al-price').placeholder = 'teraz ' + toDisp(c.current_price).toPrecision(6);
  });
  $('#alert-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const price = parseFloat($('#al-price').value);
    if (!(price > 0) || !$('#al-coin').value) return;
    state.data.alerts.push({ id: uid(), coinId: $('#al-coin').value, dir: $('#al-dir').value, priceUsd: fromDisp(price), fired: null });
    saveData();
    $('#al-price').value = '';
    if ('Notification' in window && Notification.permission === 'default') Notification.requestPermission();
    checkAlerts();
    renderAlerts();
    toast('Dodano alert.');
  });
}
