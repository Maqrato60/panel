'use strict';

/* =========================================================
 * Prawdziwy handel przez Binance (lub Binance Testnet).
 * Klucze API trzyma serwer – zaszyfrowane hasłem użytkownika.
 * ========================================================= */

const STABLES = ['USDT', 'USDC', 'FDUSD', 'BUSD', 'DAI', 'TUSD'];
const ex = { status: null, balances: [], open: [], history: [], canTrade: true, error: null, loading: false };

const tradeMode = () => (state.data.tradeMode === 'binance' ? 'binance' : 'demo');
const isReal = () => tradeMode() === 'binance' && !!ex.status?.connected;
const exPair = (coin) => coin.symbol.toUpperCase() + 'USDT';
const exFree = (asset) => ex.balances.find((b) => b.asset === asset)?.free || 0;
function exAssetPrice(asset) {
  if (STABLES.includes(asset)) return 1;
  const c = state.market.find((m) => m.symbol.toUpperCase() === asset);
  return c?.current_price ?? null;
}

/* Wspólne dla formularza zleceń: gotówka i dostępna ilość zależnie od trybu. */
function tradeCash() {
  return isReal() ? exFree('USDT') : state.data.account.cashUsd;
}
function tradeAvail(coinId) {
  if (!isReal()) return availableQty(coinId);
  const c = state.byId.get(coinId);
  return c ? exFree(c.symbol.toUpperCase()) : 0;
}

async function refreshExchange() {
  if (!account.email) {
    ex.status = null;
    renderExchange();
    return;
  }
  ex.loading = true;
  renderExchange();
  try {
    ex.status = await api('/api/exchange/status');
    if (ex.status.connected) {
      const [b, o] = await Promise.all([api('/api/exchange/balances'), api('/api/exchange/open-orders')]);
      ex.balances = b.balances;
      ex.canTrade = b.canTrade;
      ex.open = o;
      await loadExHistory();
    }
    ex.error = null;
  } catch (e) {
    ex.error = e.message;
  } finally {
    ex.loading = false;
  }
  renderExchange();
  if (tradeMode() === 'binance') updateTradeForm();
}

async function loadExHistory() {
  const coin = state.byId.get($('#t-coin').value);
  if (!coin || !ex.status?.connected) { ex.history = []; return; }
  try {
    ex.history = await api('/api/exchange/orders?symbol=' + encodeURIComponent(exPair(coin)));
  } catch {
    ex.history = [];
  }
}

function renderExchange() {
  const mode = tradeMode();
  $$('#trade-mode button').forEach((b) => b.classList.toggle('active', b.dataset.mode === mode));
  $$('.demo-only').forEach((el) => (el.hidden = mode !== 'demo'));
  $$('.bn-only').forEach((el) => (el.hidden = mode !== 'binance'));
  $('#order-panel').hidden = mode === 'binance' && !ex.status?.connected;
  $('#bn-stack').hidden = mode !== 'binance' || !ex.status?.connected;

  if (mode !== 'binance') return;
  const st = $('#bn-state');
  const connected = !!ex.status?.connected;
  $('#bn-connected').hidden = !connected;
  $('#bn-connect').hidden = true;

  if (!account.server) {
    st.innerHTML = '<p class="warn-box">Prawdziwy handel wymaga uruchomienia aplikacji przez <b>start.bat</b> / <b>start.sh</b> (serwer przechowuje zaszyfrowane klucze API).</p>';
    return;
  }
  if (!account.email) {
    st.innerHTML = `<div class="panel center"><h2>Podłącz swoje konto Binance</h2>
      <p class="muted">Aby handlować prawdziwymi pieniędzmi, zaloguj się – klucze API giełdy są szyfrowane Twoim hasłem.</p>
      <div class="btn-row center"><button class="btn primary" data-auth="login">Zaloguj się</button><button class="btn" data-auth="register">Załóż konto</button></div></div>`;
    return;
  }
  if (ex.loading && !ex.status) { st.innerHTML = '<p class="muted">Łączę z serwerem…</p>'; return; }
  if (ex.error && !connected) { st.innerHTML = `<p class="warn-box">${esc(ex.error)}</p>`; }
  else st.innerHTML = '';
  if (!connected) {
    $('#bn-connect').hidden = false;
    return;
  }

  const m = ex.status;
  $('#bn-badge').className = 'badge-big ' + (m.testnet ? 'test' : 'real');
  $('#bn-badge').textContent = m.testnet ? 'BINANCE TESTNET – pieniądze testowe' : '⚠ BINANCE – PRAWDZIWE PIENIĄDZE';
  $('#bn-key').textContent = `Klucz: ${m.keyHint}${ex.canTrade ? '' : ' · tylko odczyt (brak uprawnień do handlu)'}`;
  if (ex.error) st.innerHTML = `<p class="warn-box">${esc(ex.error)}</p>`;

  const rows = ex.balances.map((b) => {
    const price = exAssetPrice(b.asset);
    return { ...b, price, value: price != null ? (b.free + b.locked) * price : null };
  }).sort((a, b) => (b.value ?? -1) - (a.value ?? -1));
  const total = rows.reduce((s, r) => s + (r.value ?? 0), 0);
  $('#bn-value').textContent = fmtMoney(total, { digits: 2 });
  $('#bn-usdt').textContent = `${fmtNum(exFree('USDT'), 2)} USDT`;
  $('#bn-open-count').textContent = String(ex.open.length);

  $('#bn-balances').innerHTML = rows.map((r) => `<tr>
      <td><b>${esc(r.asset)}</b></td>
      <td class="r">${fmtNum(r.free)}</td>
      <td class="r hide-sm">${r.locked ? fmtNum(r.locked) : '–'}</td>
      <td class="r">${r.value != null ? fmtMoney(r.value, { digits: 2 }) : '–'}</td>
    </tr>`).join('');
  $('#bn-bal-empty').hidden = rows.length > 0;

  $('#bn-open').innerHTML = ex.open.map((o) => `<tr>
      <td><span class="badge ${o.side === 'BUY' ? 'buy' : 'sell'}">${o.side === 'BUY' ? 'Kupno' : 'Sprzedaż'}</span></td>
      <td>${esc(o.symbol)}</td>
      <td class="r">${fmtNum(Number(o.origQty))}</td>
      <td class="r">${fmtNum(Number(o.price), 8)}</td>
      <td class="r"><button class="btn small" data-bn-cancel="${esc(o.symbol)}|${esc(o.orderId)}">Anuluj</button></td>
    </tr>`).join('');
  $('#bn-open-empty').hidden = ex.open.length > 0;

  const STATUS = { FILLED: 'zrealizowane', NEW: 'otwarte', CANCELED: 'anulowane', PARTIALLY_FILLED: 'częściowo', EXPIRED: 'wygasłe', REJECTED: 'odrzucone' };
  $('#bn-history').innerHTML = ex.history.map((o) => {
    const q = Number(o.executedQty), quote = Number(o.cummulativeQuoteQty);
    return `<tr class="${o.status === 'CANCELED' ? 'dim' : ''}">
      <td>${esc(new Date(o.time).toLocaleString('pl-PL', { dateStyle: 'short', timeStyle: 'short' }))}</td>
      <td><span class="badge ${o.side === 'BUY' ? 'buy' : 'sell'}">${o.side === 'BUY' ? 'Kupno' : 'Sprzedaż'}</span> <span class="muted small">${o.type === 'LIMIT' ? 'limit' : 'rynek'}</span></td>
      <td class="r">${fmtNum(q || Number(o.origQty))}</td>
      <td class="r">${q > 0 ? fmtNum(quote / q, 8) : fmtNum(Number(o.price), 8)}</td>
      <td class="small">${esc(STATUS[o.status] || o.status)}</td>
    </tr>`;
  }).join('');
  $('#bn-hist-empty').hidden = ex.history.length > 0;
  $('#bn-hist-pair').textContent = state.byId.get($('#t-coin').value) ? exPair(state.byId.get($('#t-coin').value)) : '';
}

async function submitRealOrder() {
  const err = $('#t-error');
  const { coin, type, side, amount, limitUsd, execPrice } = tradeInputs();
  const fail = (m) => { err.textContent = m; err.hidden = false; };
  if (!coin) return fail('Wybierz monetę.');
  if (!ex.canTrade) return fail('Klucz API nie ma uprawnień do handlu.');
  if (!(amount > 0)) return fail('Podaj ilość.');
  if (type === 'limit' && !(limitUsd > 0)) return fail('Podaj cenę limitu.');
  const pair = exPair(coin);
  const body = { symbol: pair, side: side === 'buy' ? 'BUY' : 'SELL', type: type === 'limit' ? 'LIMIT' : 'MARKET' };
  const raw = parseFloat($('#t-amount').value) || 0;
  if (type === 'market' && side === 'buy' && document.querySelector('input[name=tmode]:checked').value === 'value') {
    body.quoteOrderQty = +fromDisp(raw).toFixed(2); // kwota w USDT (≈ USD)
  } else {
    body.quantity = amount;
  }
  if (type === 'limit') body.price = limitUsd;
  const value = body.quoteOrderQty ?? amount * execPrice;
  const testnet = ex.status.testnet;
  err.hidden = true;

  const ok = await confirmDialog({
    title: testnet ? 'Potwierdź zlecenie (Testnet)' : '⚠ Potwierdź PRAWDZIWE zlecenie',
    danger: !testnet,
    okText: `${side === 'buy' ? 'Kup' : 'Sprzedaj'}${testnet ? '' : ' za prawdziwe pieniądze'}`,
    html: `
      <div class="summary">
        <div><span>Giełda</span><b>${testnet ? 'Binance Testnet' : 'Binance'}</b></div>
        <div><span>Para</span><b>${esc(pair)}</b></div>
        <div><span>Zlecenie</span><b>${side === 'buy' ? 'Kupno' : 'Sprzedaż'} · ${type === 'limit' ? 'z limitem' : 'rynkowe'}</b></div>
        <div><span>Ilość</span><b>${body.quantity != null ? `${fmtNum(body.quantity)} ${esc(coin.symbol.toUpperCase())}` : `za ${fmtNum(body.quoteOrderQty, 2)} USDT`}</b></div>
        <div><span>Cena</span><b>${type === 'limit' ? fmtNum(limitUsd, 8) + ' USDT' : '≈ ' + fmtNum(execPrice, 8) + ' USDT (rynkowa)'}</b></div>
        <div><span>Wartość</span><b>≈ ${fmtNum(value, 2)} USDT</b></div>
      </div>
      ${testnet ? '<p class="muted small">To zlecenie na sieci testowej – bez prawdziwych pieniędzy.</p>'
        : '<p class="warn-box small">To jest <b>prawdziwe zlecenie</b> na Twoim koncie Binance. Cena rynkowa może się różnić od podanej, a zlecenia rynkowego nie da się cofnąć.</p>'}`,
  });
  if (!ok) return;
  const btn = $('#t-submit');
  btn.disabled = true;
  try {
    const r = await api('/api/exchange/order', { method: 'POST', body });
    $('#t-amount').value = '';
    toast(r.status === 'FILLED'
      ? `✓ ${r.side === 'BUY' ? 'Kupiono' : 'Sprzedano'} ${fmtNum(r.executedQty)} ${coin.symbol.toUpperCase()} po ~${fmtNum(r.avgPrice, 8)} USDT`
      : `Złożono zlecenie #${r.orderId} (${r.status === 'NEW' ? 'oczekuje' : r.status}).`);
    await refreshExchange();
  } catch (e) {
    fail(e.message);
  } finally {
    btn.disabled = false;
  }
}

function bindExchange() {
  $$('#trade-mode button').forEach((b) => b.addEventListener('click', () => {
    state.data.tradeMode = b.dataset.mode;
    saveData();
    renderExchange();
    renderTrade();
    if (b.dataset.mode === 'binance') refreshExchange();
  }));
  $('#bn-connect-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const er = $('#bn-error');
    er.hidden = true;
    const btn = e.submitter || $('#bn-connect-form button[type=submit]');
    btn.disabled = true;
    btn.textContent = 'Sprawdzam klucz…';
    try {
      await api('/api/exchange/connect', {
        method: 'POST',
        body: { apiKey: $('#bn-key-in').value, apiSecret: $('#bn-secret-in').value, testnet: $('#bn-testnet').checked },
      });
      $('#bn-key-in').value = '';
      $('#bn-secret-in').value = '';
      toast('Połączono z Binance.');
      await refreshExchange();
    } catch (ex2) {
      er.textContent = ex2.message;
      er.hidden = false;
    } finally {
      btn.disabled = false;
      btn.textContent = 'Połącz z Binance';
    }
  });
  $('#bn-refresh').addEventListener('click', refreshExchange);
  $('#bn-disconnect').addEventListener('click', async () => {
    const ok = await confirmDialog({ title: 'Odłączyć Binance?', html: '<p>Klucze API zostaną usunięte z serwera aplikacji. Na Binance możesz je też całkiem wyłączyć (API Management).</p>', okText: 'Odłącz' });
    if (!ok) return;
    await api('/api/exchange/disconnect', { method: 'POST', body: {} });
    ex.balances = []; ex.open = []; ex.history = [];
    await refreshExchange();
  });
  $('#t-coin').addEventListener('change', async () => { if (isReal()) { await loadExHistory(); renderExchange(); } });
  document.addEventListener('click', async (e) => {
    const b = e.target.closest('[data-bn-cancel]');
    if (!b) return;
    const [symbol, orderId] = b.dataset.bnCancel.split('|');
    b.disabled = true;
    try {
      await api('/api/exchange/cancel', { method: 'POST', body: { symbol, orderId } });
      toast('Anulowano zlecenie.');
    } catch (ex2) {
      toast(ex2.message);
    }
    refreshExchange();
  });
}
