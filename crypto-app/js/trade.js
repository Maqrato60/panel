'use strict';

/* =========================================================
 * Handel na koncie demo: wirtualne pieniądze, prawdziwe ceny.
 * Zlecenia rynkowe (natychmiast) i z limitem (gdy cena dojdzie).
 * ========================================================= */

function computeTrade() {
  const orders = state.data.orders;
  const filled = orders.filter((o) => o.status === 'filled').sort((a, b) => a.filledAt - b.filledAt)
    .map((o) => ({ coinId: o.coinId, side: o.side, amount: o.amount, priceUsd: o.fillPriceUsd, feeUsd: o.feeUsd }));
  const { map, realized } = avgCostLedger(filled);
  const open = orders.filter((o) => o.status === 'open');
  const reservedCash = open.filter((o) => o.side === 'buy').reduce((s, o) => s + o.reservedUsd, 0);
  const reservedQty = new Map();
  open.filter((o) => o.side === 'sell').forEach((o) => reservedQty.set(o.coinId, (reservedQty.get(o.coinId) || 0) + o.amount));

  const positions = [...map.values()].filter((h) => h.qty > 0).map((h) => {
    const coin = state.byId.get(h.coinId);
    const price = coin?.current_price ?? null;
    const value = price != null ? h.qty * price : 0;
    return {
      ...h, coin, price, value,
      avg: h.cost / h.qty,
      pnl: price != null ? value - h.cost : null,
      pnlPct: price != null && h.cost > 0 ? (value / h.cost - 1) * 100 : null,
      reserved: reservedQty.get(h.coinId) || 0,
    };
  }).sort((a, b) => b.value - a.value);

  const posValue = positions.reduce((s, p) => s + p.value, 0);
  const cash = state.data.account.cashUsd;
  const equity = cash + reservedCash + posValue;
  const start = state.data.account.startUsd;
  return {
    positions, realized, reservedCash, reservedQty, posValue, cash, equity,
    pnl: equity - start, pnlPct: start ? ((equity - start) / start) * 100 : 0,
    fees: orders.filter((o) => o.status === 'filled').reduce((s, o) => s + o.feeUsd, 0),
  };
}

function availableQty(coinId) {
  const t = computeTrade();
  const pos = t.positions.find((p) => p.coinId === coinId);
  return Math.max(0, (pos?.qty || 0) - (t.reservedQty.get(coinId) || 0));
}

function fillOrder(o, marketPrice) {
  const fill = o.type === 'market' ? marketPrice
    : o.side === 'buy' ? Math.min(o.limitUsd, marketPrice) : Math.max(o.limitUsd, marketPrice);
  const notional = o.amount * fill;
  const fee = notional * TRADE_FEE;
  if (o.side === 'buy') {
    if (o.type === 'limit') {
      // gotówka była zablokowana przy składaniu zlecenia – zwracamy różnicę, jeśli wyszło taniej
      state.data.account.cashUsd += o.reservedUsd - (notional + fee);
    } else {
      state.data.account.cashUsd -= notional + fee;
    }
  } else {
    state.data.account.cashUsd += notional - fee;
  }
  Object.assign(o, { status: 'filled', filledAt: Date.now(), fillPriceUsd: fill, feeUsd: fee });
  delete o.reservedUsd;
}

function placeOrder({ side, type, coinId, amount, limitUsd }) {
  if (!isLive()) throw new Error('Brak aktualnych kursów (offline lub tryb demo) – handel jest wstrzymany do czasu połączenia.');
  const coin = state.byId.get(coinId);
  if (!coin) throw new Error('Wybierz monetę.');
  if (!(amount > 0)) throw new Error('Podaj ilość większą od zera.');
  if (type === 'limit' && !(limitUsd > 0)) throw new Error('Podaj cenę limitu.');
  const price = coin.current_price;
  const execPrice = type === 'market' ? price : limitUsd;
  const acc = state.data.account;

  if (side === 'buy') {
    const need = amount * execPrice * (1 + TRADE_FEE);
    if (need > acc.cashUsd + 1e-9) throw new Error(`Za mało środków. Dostępne: ${fmtMoney(acc.cashUsd, { digits: 2 })}, potrzeba: ${fmtMoney(need, { digits: 2 })}.`);
  } else {
    const avail = availableQty(coinId);
    if (amount > avail + 1e-12) throw new Error(`Nie masz tyle ${coin.symbol.toUpperCase()}. Dostępne: ${fmtNum(avail)}.`);
  }

  const o = { id: uid(), created: Date.now(), side, type, coinId, amount, status: 'open' };
  if (type === 'limit') {
    o.limitUsd = limitUsd;
    if (side === 'buy') {
      o.reservedUsd = amount * limitUsd * (1 + TRADE_FEE);
      acc.cashUsd -= o.reservedUsd;
    }
  }
  state.data.orders.push(o);
  const marketable = type === 'market' || (side === 'buy' ? price <= limitUsd : price >= limitUsd);
  if (marketable) fillOrder(o, price);
  saveData();
  return o;
}

function processOrders() {
  if (!isLive()) return [];
  const done = [];
  for (const o of state.data.orders) {
    if (o.status !== 'open') continue;
    const c = state.byId.get(o.coinId);
    if (!c) continue;
    const p = c.current_price;
    if ((o.side === 'buy' && p <= o.limitUsd) || (o.side === 'sell' && p >= o.limitUsd)) {
      fillOrder(o, p);
      done.push(o);
      notify(`Zrealizowano zlecenie: ${o.side === 'buy' ? 'kupno' : 'sprzedaż'} ${fmtNum(o.amount)} ${c.symbol.toUpperCase()} po ${fmtMoney(o.fillPriceUsd)}`);
    }
  }
  if (done.length) saveData();
  return done;
}

function cancelOrder(id) {
  const o = state.data.orders.find((x) => x.id === id && x.status === 'open');
  if (!o) return;
  if (o.side === 'buy') state.data.account.cashUsd += o.reservedUsd;
  o.status = 'cancelled';
  o.cancelledAt = Date.now();
  delete o.reservedUsd;
  saveData();
  renderTrade();
  toast('Anulowano zlecenie.');
}

function resetAccount(startUsd) {
  state.data.orders = [];
  state.data.account = { cashUsd: startUsd, startUsd, created: Date.now() };
  state.data.snapshots.forEach((s) => delete s.e);
  saveData();
  renderAll();
}

/* ---------- Widok ---------- */
const tradeSide = () => document.querySelector('input[name=tside]:checked').value;
const amountMode = () => document.querySelector('input[name=tmode]:checked').value;

function tradeInputs() {
  const coin = state.byId.get($('#t-coin').value);
  const type = $('#t-type').value;
  const raw = parseFloat($('#t-amount').value) || 0;
  const limitUsd = fromDisp(parseFloat($('#t-limit').value) || 0);
  const execPrice = type === 'limit' ? limitUsd : coin?.current_price || 0;
  const amount = amountMode() === 'qty' ? raw : execPrice ? fromDisp(raw) / execPrice : 0;
  return { coin, type, side: tradeSide(), amount, limitUsd, execPrice };
}

function updateTradeForm() {
  const { coin, type, side, amount, execPrice } = tradeInputs();
  const sym = coin?.symbol.toUpperCase() || '';
  $('#t-limit-row').hidden = type !== 'limit';
  $('#t-unit').textContent = amountMode() === 'qty' ? sym : curCode();
  $('#t-mode-qty').textContent = sym || 'Ilość';
  $('#t-mode-val').textContent = curCode();
  const avail = coin ? tradeAvail(coin.id) : 0;
  const cash = tradeCash();
  const real = isReal();
  $('#t-coin-info').innerHTML = coin
    ? `Cena: <b>${fmtMoney(coin.current_price)}</b> ${fmtPct(coin.price_change_percentage_24h_in_currency)} · ${side === 'buy'
      ? (real ? `USDT: <b>${fmtNum(cash, 2)}</b>` : `Gotówka: <b>${fmtMoney(cash, { digits: 2 })}</b>`)
      : `Dostępne: <b>${fmtNum(avail)} ${esc(sym)}</b>`}`
    : '';
  const submit = $('#t-submit');
  submit.textContent = `${side === 'buy' ? 'Kup' : 'Sprzedaj'} ${sym}${real ? (ex.status.testnet ? ' (Testnet)' : ' – prawdziwe zlecenie') : ''}`;
  submit.className = 'btn ' + (side === 'buy' ? 'buy' : 'sell');

  const value = amount * execPrice;
  const fee = value * TRADE_FEE;
  const cashAfter = side === 'buy' ? cash - value - fee : cash + value - fee;
  $('#t-summary').innerHTML = amount > 0 && execPrice > 0 ? `
    <div><span>Ilość</span><b>${fmtNum(amount)} ${esc(sym)}</b></div>
    <div><span>Cena${type === 'limit' ? ' (limit)' : ' (rynkowa)'}</span><b>${fmtMoney(execPrice)}</b></div>
    <div><span>Wartość</span><b>${fmtMoney(value, { digits: 2 })}</b></div>
    <div><span>Prowizja ${real ? '~' : ''}0,1%</span><b>${fmtMoney(fee, { digits: 2 })}</b></div>
    <div><span>${side === 'buy' ? 'Do zapłaty' : 'Otrzymasz'}</span><b>${fmtMoney(side === 'buy' ? value + fee : value - fee, { digits: 2 })}</b></div>
    <div><span>${real ? 'USDT po transakcji (szac.)' : 'Gotówka po transakcji'}</span><b>${real ? fmtNum(cashAfter, 2) + ' USDT' : fmtMoney(cashAfter, { digits: 2 })}</b></div>` : '<div class="muted">Wpisz ilość, aby zobaczyć podsumowanie.</div>';
}

function setTradeCoin(coinId, side) {
  if (coinId && state.byId.has(coinId)) $('#t-coin').value = coinId;
  if (side) document.querySelector(`input[name=tside][value=${side}]`).checked = true;
  const c = state.byId.get($('#t-coin').value);
  if (c) $('#t-limit').value = +toDisp(c.current_price).toPrecision(6);
  $('#t-amount').value = '';
  $('#t-error').hidden = true;
  updateTradeForm();
}

function renderTrade() {
  const sel = $('#t-coin');
  const prev = sel.value;
  sel.innerHTML = coinOptions(prev || 'bitcoin');
  if (!prev && sel.value) setTradeCoin(sel.value);

  const t = computeTrade();
  $('#t-equity').textContent = fmtMoney(t.equity, { digits: 2 });
  $('#t-start').textContent = `start: ${fmtMoney(state.data.account.startUsd, { digits: 2 })}`;
  $('#t-pnl').innerHTML = signedMoney(t.pnl);
  $('#t-pnl-pct').innerHTML = fmtPct(t.pnlPct);
  $('#t-cash').textContent = fmtMoney(t.cash, { digits: 2 });
  $('#t-reserved').textContent = t.reservedCash > 0 ? `zablokowane w zleceniach: ${fmtMoney(t.reservedCash, { digits: 2 })}` : '';
  $('#t-realized').innerHTML = signedMoney(t.realized);
  $('#t-fees').textContent = `prowizje łącznie: ${fmtMoney(t.fees, { digits: 2 })}`;
  $('#t-offline').hidden = isLive() || tradeMode() === 'binance';

  $('#t-positions').innerHTML = t.positions.map((p) => `<tr class="clickable" data-coin="${esc(p.coinId)}">
      <td>${coinCell(p.coin || { name: p.coinId, symbol: '?' })}</td>
      <td class="r">${fmtNum(p.qty)}${p.reserved ? `<div class="muted small">w zleceniach: ${fmtNum(p.reserved)}</div>` : ''}</td>
      <td class="r hide-sm">${fmtMoney(p.avg)}</td>
      <td class="r">${fmtMoney(p.value, { digits: 2 })}</td>
      <td class="r">${signedMoney(p.pnl)}<div>${fmtPct(p.pnlPct)}</div></td>
      <td class="r"><button class="btn small sell" data-quick-sell="${esc(p.coinId)}">Sprzedaj</button></td>
    </tr>`).join('');
  $('#t-pos-empty').hidden = t.positions.length > 0;

  const open = state.data.orders.filter((o) => o.status === 'open').sort((a, b) => b.created - a.created);
  $('#t-open').innerHTML = open.map((o) => {
    const c = state.byId.get(o.coinId);
    const dist = c ? ((o.limitUsd / c.current_price - 1) * 100) : null;
    return `<tr>
      <td><span class="badge ${o.side}">${o.side === 'buy' ? 'Kupno' : 'Sprzedaż'}</span></td>
      <td>${esc(coinSym(o.coinId))}</td>
      <td class="r">${fmtNum(o.amount)}</td>
      <td class="r">${fmtMoney(o.limitUsd)}${dist != null ? `<div class="muted small">${dist >= 0 ? '+' : ''}${dist.toFixed(2)}% od ceny</div>` : ''}</td>
      <td class="r"><button class="btn small" data-cancel-order="${esc(o.id)}">Anuluj</button></td>
    </tr>`;
  }).join('');
  $('#t-open-empty').hidden = open.length > 0;

  const hist = state.data.orders.filter((o) => o.status !== 'open').sort((a, b) => (b.filledAt || b.cancelledAt) - (a.filledAt || a.cancelledAt)).slice(0, 100);
  $('#t-history').innerHTML = hist.map((o) => `<tr class="${o.status === 'cancelled' ? 'dim' : ''}">
      <td>${esc(new Date(o.filledAt || o.cancelledAt).toLocaleString('pl-PL', { dateStyle: 'short', timeStyle: 'short' }))}</td>
      <td><span class="badge ${o.side}">${o.side === 'buy' ? 'Kupno' : 'Sprzedaż'}</span>${o.status === 'cancelled' ? ' <span class="muted small">anulowane</span>' : ''}</td>
      <td>${esc(coinSym(o.coinId))} <span class="muted small">${o.type === 'limit' ? 'limit' : 'rynek'}</span></td>
      <td class="r">${fmtNum(o.amount)}</td>
      <td class="r">${o.status === 'filled' ? fmtMoney(o.fillPriceUsd) : '–'}</td>
      <td class="r hide-sm">${o.status === 'filled' ? fmtMoney(o.amount * o.fillPriceUsd, { digits: 2 }) : '–'}</td>
    </tr>`).join('');
  $('#t-hist-empty').hidden = hist.length > 0;
  renderExchange();
  updateTradeForm();
}

function bindTrade() {
  $('#t-coin').addEventListener('change', () => setTradeCoin());
  $('#t-type').addEventListener('change', updateTradeForm);
  ['#t-amount', '#t-limit'].forEach((s) => $(s).addEventListener('input', updateTradeForm));
  $$('input[name=tside]').forEach((r) => r.addEventListener('change', () => { $('#t-amount').value = ''; updateTradeForm(); }));
  $$('input[name=tmode]').forEach((r) => r.addEventListener('change', () => { $('#t-amount').value = ''; updateTradeForm(); }));

  $$('[data-pct]').forEach((b) => b.addEventListener('click', () => {
    const pct = +b.dataset.pct / 100;
    const { coin, side, execPrice } = tradeInputs();
    if (!coin || !execPrice) return;
    let qty = side === 'buy' ? (tradeCash() / (execPrice * (1 + TRADE_FEE))) * pct : tradeAvail(coin.id) * pct;
    qty = Math.floor(qty * 1e8) / 1e8; // zaokrąglenie w dół, żeby nie przekroczyć salda
    $('#t-amount').value = amountMode() === 'qty' ? qty : +(toDisp(qty * execPrice)).toFixed(2);
    updateTradeForm();
  }));

  $('#trade-form').addEventListener('submit', (e) => {
    e.preventDefault();
    if (tradeMode() === 'binance') { submitRealOrder(); return; }
    const err = $('#t-error');
    const { coin, type, side, amount, limitUsd } = tradeInputs();
    try {
      const o = placeOrder({ side, type, coinId: coin?.id, amount: Math.floor(amount * 1e8) / 1e8, limitUsd });
      err.hidden = true;
      $('#t-amount').value = '';
      renderAll();
      if (o.status === 'filled') toast(`✓ ${side === 'buy' ? 'Kupiono' : 'Sprzedano'} ${fmtNum(o.amount)} ${coin.symbol.toUpperCase()} po ${fmtMoney(o.fillPriceUsd)}`);
      else toast(`Złożono zlecenie z limitem: ${side === 'buy' ? 'kupno' : 'sprzedaż'} ${fmtNum(o.amount)} ${coin.symbol.toUpperCase()} po ${fmtMoney(o.limitUsd)}`);
    } catch (ex) {
      err.textContent = ex.message;
      err.hidden = false;
    }
  });
}
