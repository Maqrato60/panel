'use strict';

/* =========================================================
 * Start aplikacji, nawigacja, szczegóły monety, „Co nowego”,
 * ustawienia, instalacja (PWA) i aktualizacje
 * ========================================================= */

function renderAll() {
  $$('.cur-label').forEach((el) => (el.textContent = curCode()));
  renderDashboard();
  renderMarket();
  renderTrade();
  renderWallets();
  renderTransactions();
  renderAlerts();
  renderMyWallet();
  renderSettings();
  renderAccount();
}

let whatsNewShown = false;
function onPrices() {
  processOrders();
  checkAlerts();
  recordSnapshot();
  renderAll();
  if (!whatsNewShown) {
    whatsNewShown = true;
    showWhatsNew();
  }
  if (isLive()) updateLastVisit();
  if ($('#coin-dialog').open && state.dialogCoin) refreshCoinHeader();
}

/* ---------- Nawigacja ---------- */
function showView(name) {
  if (!document.getElementById('view-' + name)) name = 'dashboard';
  $$('.view').forEach((v) => v.classList.toggle('active', v.id === 'view-' + name));
  $$('[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === name));
  if (state.data.tab !== name) {
    state.data.tab = name;
    saveData();
  }
  window.scrollTo({ top: 0 });
}

/* ---------- Szczegóły monety ---------- */
function refreshCoinHeader() {
  const c = state.byId.get(state.dialogCoin.id) || state.dialogCoin;
  state.dialogCoin = c;
  $('#dlg-title').innerHTML = coinCell(c);
  $('#dlg-price').textContent = fmtMoney(c.current_price);
  $('#dlg-change').innerHTML = fmtPct(c.price_change_percentage_24h_in_currency) + ' <small class="muted">24h</small>';
  const demoQty = computeTrade().positions.find((p) => p.coinId === c.id)?.qty || 0;
  const walletQty = state.data.wallets.filter((w) => NETWORKS[w.network]?.coinId === c.id).reduce((s, w) => s + (w.balance || 0), 0);
  $('#dlg-stats').innerHTML = [
    ['Kapitalizacja', c.market_cap ? fmtCompact(c.market_cap) : '–'],
    ['Wolumen 24h', c.total_volume ? fmtCompact(c.total_volume) : '–'],
    ['Max 24h', fmtMoney(c.high_24h)],
    ['Min 24h', fmtMoney(c.low_24h)],
    ['ATH (rekord)', fmtMoney(c.ath)],
    ['Portfel (transakcje)', fmtNum(Math.max(0, qtyOf(c.id)))],
    ['Na adresach', fmtNum(walletQty)],
    ['Konto demo', fmtNum(demoQty)],
  ].map(([k, v]) => `<div><span>${k}</span>${v}</div>`).join('');
  $('#dlg-watch').textContent = state.data.watchlist.includes(c.id) ? '★ Obserwujesz' : '☆ Obserwuj';
}
function openCoin(id) {
  const c = state.byId.get(id);
  if (!c) return;
  state.dialogCoin = c;
  refreshCoinHeader();
  if (!$('#coin-dialog').open) $('#coin-dialog').showModal();
  drawCoinChart();
}
async function drawCoinChart() {
  const c = state.dialogCoin;
  const days = state.dialogDays;
  const svg = $('#chart');
  svg.setAttribute('viewBox', '0 0 640 260');
  svg.innerHTML = '<text x="320" y="130" text-anchor="middle" fill="#8a94ab" font-size="14">Ładowanie…</text>';
  $$('#dlg-ranges button').forEach((b) => b.classList.toggle('active', +b.dataset.days === days));
  let res;
  try {
    res = await loadHistory(c, days);
  } catch {
    svg.innerHTML = '<text x="320" y="130" text-anchor="middle" fill="#ef4444" font-size="14">Nie udało się pobrać wykresu (limit API?) – spróbuj za chwilę</text>';
    return;
  }
  if (state.dialogCoin !== c || state.dialogDays !== days) return;
  $('#dlg-chart-note').hidden = !res.demo;
  drawLineChart(svg, $('#chart-tip'), res.prices, { days });
}

/* ---------- Co nowego od ostatniej wizyty ---------- */
function updateLastVisit() {
  const ids = new Set([...state.data.watchlist, ...computePortfolio().list.map((h) => h.coinId), ...computeTrade().positions.map((p) => p.coinId)]);
  state.market.slice(0, 20).forEach((c) => ids.add(c.id));
  const prices = {};
  ids.forEach((id) => { const c = state.byId.get(id); if (c) prices[id] = c.current_price; });
  state.data.lastVisit = { t: Date.now(), v: computePortfolio().value, e: computeTrade().equity, prices };
  saveData();
}

function changeRow(label, before, now) {
  const diff = now - before;
  return `<div class="wn-row"><span>${label}</span><span>${fmtMoney(before, { digits: 2 })} → <b>${fmtMoney(now, { digits: 2 })}</b> ${signedMoney(diff)} ${before > 0 ? fmtPct((diff / before) * 100) : ''}</span></div>`;
}

function showWhatsNew(force = false) {
  const prev = state.prevVisit;
  const seen = state.data.seenVersion;
  const versionChanged = seen !== APP_VERSION;
  const away = prev ? Date.now() - prev.t : 0;
  if (!force) {
    if (state.data.showWhatsNew === false && !versionChanged) return;
    if (!versionChanged && (!prev || away < 10 * 60_000)) return;
  }
  const parts = [];

  if (!seen && !prev) {
    parts.push(`<p>Witaj w <b>KryptoPortfelu</b>! Oto, co możesz tu robić:</p>
      <ul class="wn-list">
        <li><b>Rynek</b> – kursy 100 największych kryptowalut na żywo, wykresy, obserwowane ★</li>
        <li><b>Handel</b> – ćwicz na koncie demo (wirtualne ${fmtMoney(state.data.account.startUsd, { digits: 0 })}, prawdziwe ceny) albo handluj na prawdziwym <b>Binance</b> (najpierw Testnet)</li>
        <li><b>Portfel</b> – własny portfel BTC, ETH i BNB: utwórz go lub odtwórz z frazy, odbieraj i wysyłaj kryptowaluty</li>
        <li><b>Adresy</b> – podgląd sald dowolnych adresów BTC, ETH, SOL… z kodem QR</li>
        <li><b>Transakcje</b> i <b>Alerty</b> – zapisuj zakupy, licz zysk i ustaw powiadomienia o cenach</li>
      </ul>
      <p class="muted small">Dane zapisują się na tym urządzeniu. Załóż konto (👤 Zaloguj), aby synchronizować je między urządzeniami. Przy każdym powrocie zobaczysz tu podsumowanie zmian.</p>`);
  } else if (versionChanged) {
    const newer = CHANGELOG.filter((c) => !seen || c.v > seen);
    parts.push(`<h3>Nowa wersja ${esc(APP_VERSION)}</h3><ul class="wn-list">${newer.flatMap((c) => c.items).map((i) => `<li>${esc(i)}</li>`).join('')}</ul>`);
  }

  if (prev) {
    const sec = [];
    const pf = computePortfolio();
    const tr = computeTrade();
    if (prev.v > 0 || pf.value > 0) sec.push(changeRow('Portfel', prev.v || 0, pf.value));
    if (prev.e != null && (state.data.orders.length || prev.e !== tr.equity)) sec.push(changeRow('Konto demo', prev.e, tr.equity));

    const moves = Object.entries(prev.prices || {})
      .map(([id, p]) => { const c = state.byId.get(id); return c && p ? { c, pct: (c.current_price / p - 1) * 100 } : null; })
      .filter(Boolean);
    const mine = new Set([...state.data.watchlist, ...pf.list.map((h) => h.coinId), ...tr.positions.map((p) => p.coinId)]);
    const mineMoves = moves.filter((m) => mine.has(m.c.id)).sort((a, b) => Math.abs(b.pct) - Math.abs(a.pct)).slice(0, 8);
    if (mineMoves.length) {
      sec.push(`<div class="wn-sub">Twoje i obserwowane monety</div><div class="wn-moves">${mineMoves.map((m) =>
        `<button class="chip" data-coin="${esc(m.c.id)}">${esc(m.c.symbol.toUpperCase())} ${fmtMoney(m.c.current_price)} ${fmtPct(m.pct)}</button>`).join('')}</div>`);
    }
    const filled = state.data.orders.filter((o) => o.status === 'filled' && o.type === 'limit' && o.filledAt > prev.t);
    if (filled.length) {
      sec.push(`<div class="wn-sub">Zrealizowane zlecenia</div><ul class="wn-list">${filled.map((o) =>
        `<li>${o.side === 'buy' ? 'Kupno' : 'Sprzedaż'} ${fmtNum(o.amount)} ${esc(coinSym(o.coinId))} po ${fmtMoney(o.fillPriceUsd)}</li>`).join('')}</ul>`);
    }
    const fired = state.data.alerts.filter((a) => a.fired && a.fired > prev.t);
    if (fired.length) {
      sec.push(`<div class="wn-sub">Alerty</div><ul class="wn-list">${fired.map((a) =>
        `<li>${esc(coinName(a.coinId))} ${a.dir === 'above' ? 'powyżej' : 'poniżej'} ${fmtMoney(a.priceUsd)}</li>`).join('')}</ul>`);
    }
    parts.push(`<h3>Od ostatniej wizyty <span class="muted small">(${esc(timeAgo(prev.t))})</span></h3>${sec.join('') || '<p class="muted">Bez większych zmian w Twoich aktywach.</p>'}`);
  }

  const top = [...state.market].filter((c) => (c.market_cap_rank ?? 999) <= 100 && c.price_change_percentage_24h_in_currency != null)
    .sort((a, b) => b.price_change_percentage_24h_in_currency - a.price_change_percentage_24h_in_currency);
  const btc = state.byId.get('bitcoin');
  if (top.length) {
    parts.push(`<h3>Rynek teraz</h3>
      ${btc ? `<div class="wn-row"><span>Bitcoin</span><span><b>${fmtMoney(btc.current_price)}</b> ${fmtPct(btc.price_change_percentage_24h_in_currency)} 24h</span></div>` : ''}
      <div class="wn-sub">Najwięcej zyskują (24h)</div>
      <div class="wn-moves">${top.slice(0, 3).map((c) => `<button class="chip" data-coin="${esc(c.id)}">${esc(c.symbol.toUpperCase())} ${fmtPct(c.price_change_percentage_24h_in_currency)}</button>`).join('')}</div>
      <div class="wn-sub">Najwięcej tracą (24h)</div>
      <div class="wn-moves">${top.slice(-3).reverse().map((c) => `<button class="chip" data-coin="${esc(c.id)}">${esc(c.symbol.toUpperCase())} ${fmtPct(c.price_change_percentage_24h_in_currency)}</button>`).join('')}</div>`);
  }
  if (!isLive()) {
    parts.push(`<p class="warn-box">${state.source === 'cache'
      ? `Brak połączenia – pokazuję kursy zapisane ${esc(timeAgo(state.updatedAt))}.`
      : 'Brak połączenia z internetem – pokazuję dane przykładowe.'}</p>`);
  }

  $('#wn-body').innerHTML = parts.join('');
  $('#wn-title').textContent = !seen && !prev ? 'Witaj!' : 'Co nowego';
  state.data.seenVersion = APP_VERSION;
  saveData();
  if (!$('#whatsnew-dialog').open) $('#whatsnew-dialog').showModal();
}

/* ---------- Ustawienia ---------- */
function renderSettings() {
  $('#set-version').textContent = APP_VERSION;
  $('#set-whatsnew').checked = state.data.showWhatsNew !== false;
  $('#demo-start').placeholder = toDisp(state.data.account.startUsd).toFixed(0);
  const perm = 'Notification' in window ? Notification.permission : 'unsupported';
  $('#notif-state').textContent = { granted: 'włączone', denied: 'zablokowane w przeglądarce', default: 'wyłączone', unsupported: 'nieobsługiwane' }[perm];
  $('#notif-btn').hidden = perm !== 'default';
  const used = new Blob([localStorage.getItem(STORE_KEY) || '', localStorage.getItem(CACHE_KEY) || '']).size;
  $('#set-storage').textContent = `${(used / 1024).toFixed(0)} KB`;
  $('#changelog').innerHTML = CHANGELOG.map((c) => `<li><b>${esc(c.v)}</b> <span class="muted small">${esc(c.date)}</span><ul>${c.items.map((i) => `<li>${esc(i)}</li>`).join('')}</ul></li>`).join('');
  const standalone = IS_DESKTOP || window.matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  $('#install-state').textContent = IS_DESKTOP ? '✓ Aplikacja desktopowa (zainstalowana instalatorem)' : standalone ? '✓ Uruchomiona jako zainstalowana aplikacja'
    : location.protocol === 'file:' ? 'Aby zainstalować, uruchom aplikację przez start.sh / start.bat (adres http://localhost:8080)'
      : deferredPrompt ? 'Możesz zainstalować aplikację na tym urządzeniu.'
        : 'W Chrome/Edge: ikona instalacji w pasku adresu. Na iPhonie: Udostępnij → „Do ekranu początkowego”.';
}

function exportAll() {
  const blob = new Blob([JSON.stringify({ app: 'KryptoPortfel', version: APP_VERSION, exported: new Date().toISOString(), data: state.data }, null, 2)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `kryptoportfel-kopia-${today()}.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
async function importAll(file) {
  try {
    const json = JSON.parse(await file.text());
    const raw = json.data || json; // obsługa też starego formatu (v1)
    if (!Array.isArray(raw.transactions)) throw new Error('to nie jest kopia KryptoPortfela');
    const okTx = raw.transactions.every((t) => ['buy', 'sell'].includes(t.type) && typeof t.coinId === 'string'
      && Number.isFinite(t.amount) && Number.isFinite(t.priceUsd) && /^\d{4}-\d{2}-\d{2}$/.test(t.date));
    if (!okTx) throw new Error('niepoprawne transakcje w pliku');
    const okW = (raw.wallets || []).every((w) => NETWORKS[w.network] && NETWORKS[w.network].re.test(w.address));
    if (!okW) throw new Error('niepoprawne adresy portfeli w pliku');
    if (!confirm(`Zaimportować kopię (${raw.transactions.length} transakcji, ${(raw.wallets || []).length} adresów, ${(raw.orders || []).length} zleceń)? Obecne dane zostaną zastąpione.`)) return;
    raw.transactions.forEach((t) => { t.feeUsd = Number(t.feeUsd) || 0; t.id ||= uid(); t.created ||= Date.now(); });
    state.data = migrate(raw);
    saveData();
    $('#currency').value = state.data.currency;
    toast('Zaimportowano dane.');
    loadMarket();
  } catch (ex) {
    toast('Błąd importu: ' + ex.message);
  }
}

/* ---------- Instalacja i aktualizacje (PWA) ---------- */
const IS_DESKTOP = /\bElectron\//.test(navigator.userAgent) || new URLSearchParams(location.search).has('desktop');
let deferredPrompt = null;
let swReg = null;
let updateRequested = false;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  if (IS_DESKTOP) return;
  deferredPrompt = e;
  $$('.install-btn').forEach((b) => (b.hidden = false));
  renderSettings();
});
window.addEventListener('appinstalled', () => {
  deferredPrompt = null;
  $$('.install-btn').forEach((b) => (b.hidden = true));
  toast('Zainstalowano aplikację KryptoPortfel 🎉');
});
async function installApp() {
  if (!deferredPrompt) {
    showView('settings');
    return;
  }
  deferredPrompt.prompt();
  await deferredPrompt.userChoice;
  deferredPrompt = null;
  $$('.install-btn').forEach((b) => (b.hidden = true));
}
function showUpdateBanner() {
  $('#update-banner').hidden = false;
}
function registerSW() {
  if (!('serviceWorker' in navigator) || location.protocol === 'file:') return;
  navigator.serviceWorker.register('sw.js').then((reg) => {
    swReg = reg;
    if (reg.waiting && navigator.serviceWorker.controller) showUpdateBanner();
    reg.addEventListener('updatefound', () => {
      const nw = reg.installing;
      nw?.addEventListener('statechange', () => {
        if (nw.state === 'installed' && navigator.serviceWorker.controller) showUpdateBanner();
      });
    });
    setInterval(() => reg.update().catch(() => {}), 60 * 60_000);
  }).catch((e) => console.warn('Service worker:', e));
  // Przeładuj tylko wtedy, gdy użytkownik sam kliknął „Zaktualizuj”
  // (przy pierwszej instalacji service worker też przejmuje stronę – wtedy nic nie robimy).
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!updateRequested) return;
    updateRequested = false;
    location.reload();
  });
}

/* ---------- Zdarzenia ---------- */
function bindMain() {
  $$('[data-view]').forEach((b) => b.addEventListener('click', () => showView(b.dataset.view)));
  $('#refresh').addEventListener('click', () => {
    loadMarket();
    if (state.data.wallets.length) refreshWallets();
    if (mw.vault) refreshOwnBalances();
    if (tradeMode() === 'binance') refreshExchange();
  });
  $('#whatsnew-open').addEventListener('click', () => showWhatsNew(true));
  $('#currency').value = state.data.currency;
  $('#currency').addEventListener('change', (e) => {
    state.data.currency = e.target.value;
    saveData();
    renderAll();
    const c = state.byId.get($('#t-coin').value);
    if (c) $('#t-limit').value = +toDisp(c.current_price).toPrecision(6);
    if ($('#coin-dialog').open) openCoin(state.dialogCoin.id);
  });
  $('#search').addEventListener('input', renderMarket);
  $('#only-watch').addEventListener('change', renderMarket);

  $$('#pf-ranges button').forEach((b) => b.addEventListener('click', () => { pfRange = +b.dataset.days; renderValueChart(); }));
  $$('#pf-series button').forEach((b) => b.addEventListener('click', () => { pfSeries = b.dataset.series; renderValueChart(); }));

  document.addEventListener('click', (e) => {
    if (handleWalletClick(e)) return;
    const attr = (name) => e.target.closest(`[${name}]`)?.getAttribute(name);
    let v;
    if ((v = attr('data-star'))) { e.stopPropagation(); toggleWatch(v); return; }
    if ((v = attr('data-del-tx'))) { deleteTransaction(v); return; }
    if ((v = attr('data-del-alert'))) {
      state.data.alerts = state.data.alerts.filter((x) => x.id !== v);
      saveData(); renderAlerts();
      return;
    }
    if ((v = attr('data-cancel-order'))) { cancelOrder(v); return; }
    if ((v = attr('data-quick-sell'))) { setTradeCoin(v, 'sell'); $('#t-amount').focus(); return; }
    if ((v = attr('data-coin'))) {
      if ($('#whatsnew-dialog').open) $('#whatsnew-dialog').close();
      openCoin(v);
    }
  });
  document.addEventListener('change', (e) => {
    const id = e.target.getAttribute?.('data-w-include');
    if (!id) return;
    const w = state.data.wallets.find((x) => x.id === id);
    if (w) { w.include = e.target.checked; saveData(); renderDashboard(); }
  });

  // dialogi: klik w tło zamyka
  $$('dialog').forEach((d) => d.addEventListener('click', (e) => { if (e.target === d) d.close(); }));
  $('#dlg-close').addEventListener('click', () => $('#coin-dialog').close());
  $('#wn-close').addEventListener('click', () => $('#whatsnew-dialog').close());
  $('#wn-ok').addEventListener('click', () => $('#whatsnew-dialog').close());
  $$('#dlg-ranges button').forEach((b) => b.addEventListener('click', () => { state.dialogDays = +b.dataset.days; drawCoinChart(); }));
  $('#dlg-watch').addEventListener('click', () => { toggleWatch(state.dialogCoin.id); refreshCoinHeader(); });
  const toTrade = (side) => {
    $('#coin-dialog').close();
    showView('trade');
    setTradeCoin(state.dialogCoin.id, side);
    $('#t-amount').focus();
  };
  $('#dlg-buy').addEventListener('click', () => toTrade('buy'));
  $('#dlg-sell').addEventListener('click', () => toTrade('sell'));
  $('#dlg-alert').addEventListener('click', () => {
    $('#coin-dialog').close();
    showView('alerts');
    $('#al-coin').value = state.dialogCoin.id;
    $('#al-coin').dispatchEvent(new Event('change'));
    $('#al-price').focus();
  });
  $('#dlg-tx').addEventListener('click', () => {
    $('#coin-dialog').close();
    showView('transactions');
    $('#tx-coin').value = state.dialogCoin.id;
    fillCurrentPrice();
    $('#tx-amount').focus();
  });

  // ustawienia
  $$('.install-btn').forEach((b) => b.addEventListener('click', installApp));
  $('#update-btn').addEventListener('click', () => {
    if (swReg?.waiting) {
      updateRequested = true;
      swReg.waiting.postMessage('skipWaiting');
    } else {
      location.reload();
    }
  });
  $('#check-update').addEventListener('click', async () => {
    if (!swReg) return toast('Sprawdzanie aktualizacji działa po uruchomieniu przez start.sh / start.bat.');
    await swReg.update().catch(() => {});
    setTimeout(() => (swReg.waiting || swReg.installing ? showUpdateBanner() : toast(`Masz najnowszą wersję (${APP_VERSION}).`)), 1500);
  });
  $('#set-whatsnew').addEventListener('change', (e) => { state.data.showWhatsNew = e.target.checked; saveData(); });
  $('#notif-btn').addEventListener('click', async () => { await Notification.requestPermission(); renderSettings(); });
  $('#export-all').addEventListener('click', exportAll);
  $('#import-all').addEventListener('change', (e) => { const f = e.target.files[0]; if (f) importAll(f); e.target.value = ''; });
  $('#wipe-all').addEventListener('click', () => {
    if (!confirm('Usunąć WSZYSTKIE dane aplikacji (transakcje, adresy, konto demo, alerty)? Tej operacji nie można cofnąć.')) return;
    if (!confirm('Na pewno? Rozważ najpierw eksport kopii.')) return;
    localStorage.removeItem(STORE_KEY);
    location.reload();
  });
  $('#demo-reset').addEventListener('click', () => {
    const v = parseFloat($('#demo-start').value);
    const start = v > 0 ? fromDisp(v) : state.data.account.startUsd;
    if (!confirm(`Zresetować konto demo? Pozycje i zlecenia zostaną usunięte, saldo: ${fmtMoney(start, { digits: 2 })}.`)) return;
    resetAccount(start);
    $('#demo-start').value = '';
    toast('Konto demo zresetowane.');
  });

  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && (!state.updatedAt || Date.now() - state.updatedAt > REFRESH_MS)) loadMarket();
  });
  window.addEventListener('online', () => { toast('Połączono z internetem – odświeżam kursy.'); loadMarket(); });
  window.addEventListener('offline', () => toast('Brak internetu – aplikacja działa na zapisanych danych.'));
}

/* ---------- Start ---------- */
function init() {
  bindTransactions();
  bindAlerts();
  bindTrade();
  bindWallets();
  bindAccount();
  bindExchange();
  bindMyWallet();
  bindMain();
  showView(new URLSearchParams(location.search).get('tab') || state.data.tab || 'dashboard');

  const cache = loadCache();
  if (cache) {
    applyCache(cache);
    state.byId = new Map(state.market.map((c) => [c.id, c]));
    updateStatus();
    renderAll(); // natychmiastowy start z zapisanymi kursami
  }
  initAccount().then(() => {
    loadMarket().then(() => {
      if (!$('#tx-price').value) fillCurrentPrice();
      if (state.data.wallets.length) refreshWallets();
      if (mw.vault) refreshOwnBalances();
      if (tradeMode() === 'binance') refreshExchange();
    });
  });
  setInterval(() => { if (!document.hidden) loadMarket(); }, REFRESH_MS);
  setInterval(() => {
    if (document.hidden) return;
    if (state.data.wallets.length) refreshWallets();
    if (mw.vault) refreshOwnBalances();
    if (isReal()) refreshExchange();
  }, 5 * 60_000);
  registerSW();
}

init();
