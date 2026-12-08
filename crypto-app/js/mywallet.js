'use strict';

/* =========================================================
 * Mój portfel – własne klucze (jak Exodus), tylko na tym urządzeniu.
 *  - fraza seed (BIP39, 12 słów) szyfrowana hasłem: PBKDF2-SHA256 600 000 iteracji + AES-256-GCM,
 *  - fraza jest odszyfrowywana tylko na chwilę – do podpisania transakcji lub pokazania kopii,
 *  - nigdy nie trafia na serwer ani do synchronizacji,
 *  - operacje kryptograficzne: js/vendor/wallet-lib.js (@scure/*, ethers).
 * ========================================================= */

const VAULT_KEY = 'kryptoportfel.vault';
const PBKDF2_ITER = 600_000;

const OWN = {
  btc: {
    symbol: 'BTC', coinId: 'bitcoin', color: '#f7931a', kind: 'btc',
    net: (t) => (t ? 'Bitcoin Testnet4' : 'Bitcoin'),
    api: (t) => (t ? 'https://mempool.space/testnet4/api' : 'https://mempool.space/api'),
    addrUrl: (a, t) => `https://mempool.space/${t ? 'testnet4/' : ''}address/${a}`,
    txUrl: (h, t) => `https://mempool.space/${t ? 'testnet4/' : ''}tx/${h}`,
    uri: 'bitcoin',
  },
  eth: {
    symbol: 'ETH', coinId: 'ethereum', color: '#627eea', kind: 'evm',
    net: (t) => (t ? 'Ethereum Sepolia (testnet)' : 'Ethereum'),
    rpc: (t) => (t ? 'https://ethereum-sepolia-rpc.publicnode.com' : 'https://ethereum-rpc.publicnode.com'),
    chainId: (t) => (t ? 11155111 : 1),
    addrUrl: (a, t) => `https://${t ? 'sepolia.' : ''}etherscan.io/address/${a}`,
    txUrl: (h, t) => `https://${t ? 'sepolia.' : ''}etherscan.io/tx/${h}`,
    uri: 'ethereum',
  },
  bnb: {
    symbol: 'BNB', coinId: 'binancecoin', color: '#f0b90b', kind: 'evm',
    net: (t) => (t ? 'BNB Smart Chain Testnet' : 'BNB Smart Chain (BEP-20)'),
    rpc: (t) => (t ? 'https://bsc-testnet-rpc.publicnode.com' : 'https://bsc-rpc.publicnode.com'),
    chainId: (t) => (t ? 97 : 56),
    addrUrl: (a, t) => `https://${t ? 'testnet.' : ''}bscscan.com/address/${a}`,
    txUrl: (h, t) => `https://${t ? 'testnet.' : ''}bscscan.com/tx/${h}`,
    uri: null,
  },
};

const mw = { vault: loadVault(), flow: null, send: null, busy: false };

function loadVault() {
  try { return JSON.parse(localStorage.getItem(VAULT_KEY)); } catch { return null; }
}
function saveVault() {
  localStorage.setItem(VAULT_KEY, JSON.stringify(mw.vault));
}
const netKey = () => (mw.vault?.testnet ? 'test' : 'main');
const ownAddr = (asset) => (asset === 'btc' ? mw.vault.addr[netKey()].btc : mw.vault.addr[netKey()].evm);
const ownBal = (asset) => mw.vault?.balances?.[netKey()]?.[asset] || null;
const cryptoReady = () => !!(window.crypto?.subtle && window.WalletLib);

/* ---------- Szyfrowanie sejfu ---------- */
const b64 = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf)));
const unb64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
async function vaultKey(password, salt, iter) {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: iter, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
async function encryptSecret(mnemonic, password) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await vaultKey(password, salt, PBKDF2_ITER);
  const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, new TextEncoder().encode(JSON.stringify({ mnemonic })));
  return { kdf: 'PBKDF2-SHA256', iter: PBKDF2_ITER, salt: b64(salt), iv: b64(iv), ct: b64(ct) };
}
async function decryptSecret(password) {
  const s = mw.vault.secret;
  try {
    const key = await vaultKey(password, unb64(s.salt), s.iter);
    const pt = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64(s.iv) }, key, unb64(s.ct));
    return JSON.parse(new TextDecoder().decode(pt)).mnemonic;
  } catch {
    throw new Error('Nieprawidłowe hasło portfela.');
  }
}

async function createVault(mnemonic, password, testnet) {
  const m = WalletLib.normalizeMnemonic(mnemonic);
  const main = WalletLib.deriveAddresses(m, false);
  const test = WalletLib.deriveAddresses(m, true);
  mw.vault = {
    v: 1, created: Date.now(), testnet: !!testnet,
    secret: await encryptSecret(m, password),
    addr: { main: { btc: main.btc, evm: main.evm }, test: { btc: test.btc, evm: test.evm } },
    balances: { main: {}, test: {} },
  };
  saveVault();
}

/* ---------- Salda ---------- */
async function refreshOwnBalances() {
  if (!mw.vault) return;
  const t = mw.vault.testnet;
  const key = netKey();
  const jobs = Object.entries(OWN).map(async ([asset, n]) => {
    try {
      const r = n.kind === 'btc' ? await esploraBalance(n.api(t), ownAddr(asset)) : await evmBalance(n.rpc(t), ownAddr(asset));
      mw.vault.balances[key][asset] = { v: r.balance, at: Date.now() };
    } catch (e) {
      const prev = mw.vault.balances[key][asset] || {};
      mw.vault.balances[key][asset] = { ...prev, err: e.message || 'błąd sieci' };
    }
  });
  await Promise.all(jobs);
  saveVault();
  renderMyWallet();
  renderDashboard();
}

/** Do wartości portfela wliczamy tylko prawdziwą sieć (nie testnet). */
function ownHoldings() {
  if (!mw.vault || mw.vault.testnet) return [];
  return Object.entries(OWN).map(([asset, n]) => ({ coinId: n.coinId, qty: mw.vault.balances.main?.[asset]?.v || 0 })).filter((h) => h.qty > 0);
}

/* ---------- Widok ---------- */
function renderMyWallet() {
  const root = $('#mw-root');
  if (!root) return;
  if (!cryptoReady()) {
    root.innerHTML = '<p class="warn-box">Portfel wymaga bezpiecznego połączenia – uruchom aplikację przez <b>start.bat</b> / <b>start.sh</b> (adres http://localhost:8080).</p>';
    return;
  }
  if (mw.flow) return renderFlow(root);
  if (!mw.vault) {
    root.innerHTML = `
      <div class="grid-2 even">
        <div class="panel">
          <h2>Twój własny portfel kryptowalut</h2>
          <p>Klucze należą tylko do Ciebie i są zapisane wyłącznie na tym urządzeniu – zaszyfrowane Twoim hasłem. Obsługiwane: <b>Bitcoin, Ethereum, BNB</b>.</p>
          <label class="chk"><input type="checkbox" id="mw-test-choice"> Zacznij od sieci testowej (darmowe monety testowe – polecane do nauki)</label>
          <div class="btn-row">
            <button class="btn primary" data-mw="create">＋ Utwórz nowy portfel</button>
            <button class="btn" data-mw="restore">Odtwórz z frazy (12/24 słowa)</button>
          </div>
        </div>
        <div class="panel">
          <h2>⚠ Zanim zaczniesz – przeczytaj</h2>
          <ul class="wn-list small">
            <li>Fraza odzyskiwania (12 słów) <b>to Twoje pieniądze</b>. Kto ją zna, może je zabrać.</li>
            <li>Zapisz ją <b>na papierze</b>. Nie rób zdjęć, nie wysyłaj nikomu, nie wpisuj na stronach.</li>
            <li>Jeśli zgubisz frazę i hasło lub wyczyścisz przeglądarkę – <b>nikt nie odzyska środków</b>.</li>
            <li>Ta aplikacja nie przeszła zewnętrznego audytu bezpieczeństwa. Dla dużych kwot używaj portfela sprzętowego (Ledger, Trezor).</li>
            <li>Ta sama fraza działa w Exodusie, Trezorze i Ledgerze (standard BIP39/BIP84/BIP44).</li>
          </ul>
        </div>
      </div>`;
    return;
  }

  const t = mw.vault.testnet;
  const cards = Object.entries(OWN).map(([asset, n]) => {
    const b = ownBal(asset);
    const price = state.byId.get(n.coinId)?.current_price;
    const val = b?.v != null && price != null && !t ? b.v * price : null;
    return `<div class="wallet-card own">
      <div class="w-head">
        <span class="net-badge" style="--c:${n.color}">${n.symbol}</span>
        <div class="grow"><div><b>${esc(n.net(t))}</b></div>
          <div class="mono muted small" title="${esc(ownAddr(asset))}">${esc(shortAddr(ownAddr(asset)))}</div></div>
        <div class="r"><div class="w-bal">${b?.v != null ? `${fmtNum(b.v)} ${n.symbol}` : '–'}</div>
          <div class="muted">${val != null ? fmtMoney(val, { digits: 2 }) : t ? 'testnet' : ''}</div></div>
      </div>
      ${b?.err ? `<div class="w-meta down">Nie udało się odświeżyć: ${esc(b.err)}</div>` : `<div class="w-meta">${b?.at ? 'Saldo z ' + esc(timeAgo(b.at)) : 'Pobieram saldo…'}</div>`}
      <div class="w-actions">
        <button class="btn small primary" data-mw="receive" data-asset="${asset}">⬇ Odbierz</button>
        <button class="btn small buy" data-mw="send" data-asset="${asset}">⬆ Wyślij</button>
        <a class="btn small" href="${esc(n.addrUrl(ownAddr(asset), t))}" target="_blank" rel="noopener noreferrer">Historia ↗</a>
      </div>
    </div>`;
  }).join('');
  const total = t ? null : ownHoldings().reduce((s, h) => s + h.qty * (state.byId.get(h.coinId)?.current_price || 0), 0);
  root.innerHTML = `
    ${t ? '<p class="warn-box">🧪 <b>Sieć testowa</b> – monety nie mają wartości. Darmowe monety testowe zdobędziesz w tzw. „faucetach” (np. wyszukaj „testnet4 faucet”, „Sepolia faucet”).</p>' : ''}
    <div class="cards">
      <div class="card"><div class="label">Wartość portfela</div><div class="value">${total != null ? fmtMoney(total, { digits: 2 }) : 'testnet'}</div>
        <div class="sub muted">${t ? 'sieć testowa' : 'Bitcoin, Ethereum, BNB'}</div></div>
    </div>
    <div class="panel">
      <div class="panel-head">
        <h2>Moje aktywa</h2>
        <div class="filters">
          <button class="btn small" data-mw="refresh">⟳ Odśwież</button>
          <button class="btn small" data-mw="network">${t ? 'Przełącz na prawdziwą sieć' : 'Przełącz na testnet'}</button>
        </div>
      </div>
      <div class="wallet-list">${cards}</div>
    </div>
    <div class="panel">
      <h2>Bezpieczeństwo</h2>
      <p class="muted small">Fraza odzyskiwania jest zaszyfrowana Twoim hasłem (PBKDF2 600 000 + AES-256) i zapisana tylko na tym urządzeniu. Każda wysyłka wymaga hasła.</p>
      <div class="btn-row">
        <button class="btn" data-mw="reveal">🔑 Pokaż frazę odzyskiwania</button>
        <button class="btn danger" data-mw="remove">Usuń portfel z tego urządzenia</button>
      </div>
    </div>`;
}

/* ---------- Tworzenie i odtwarzanie ---------- */
function renderFlow(root) {
  const f = mw.flow;
  if (f.step === 'show') {
    root.innerHTML = `<div class="panel narrow-panel">
      <h2>Krok 1/3 · Zapisz frazę odzyskiwania</h2>
      <p class="warn-box small">Zapisz te 12 słów <b>na papierze, w tej kolejności</b>. To jedyny sposób odzyskania portfela. Nie rób zrzutu ekranu i nie kopiuj do schowka.</p>
      <ol class="seed-grid">${f.mnemonic.split(' ').map((w) => `<li>${esc(w)}</li>`).join('')}</ol>
      <label class="chk"><input type="checkbox" id="mw-saved"> Zapisałem frazę w bezpiecznym miejscu</label>
      <div class="btn-row"><button class="btn" data-mw="cancel">Anuluj</button><button class="btn primary" data-mw="to-verify">Dalej</button></div>
    </div>`;
  } else if (f.step === 'verify') {
    root.innerHTML = `<div class="panel narrow-panel">
      <h2>Krok 2/3 · Sprawdźmy, czy masz frazę</h2>
      <p class="muted">Wpisz słowa o podanych numerach:</p>
      <form id="mw-verify" class="form">
        ${f.check.map((i) => `<label>Słowo nr ${i + 1} <input type="text" data-idx="${i}" autocomplete="off" autocapitalize="none" spellcheck="false" required></label>`).join('')}
        <p id="mw-error" class="error" hidden></p>
        <div class="btn-row"><button type="button" class="btn" data-mw="back-show">Wróć</button><button class="btn primary" type="submit">Dalej</button></div>
      </form></div>`;
  } else if (f.step === 'password' || f.step === 'restore') {
    const restore = f.step === 'restore';
    root.innerHTML = `<div class="panel narrow-panel">
      <h2>${restore ? 'Odtwórz portfel z frazy' : 'Krok 3/3 · Ustaw hasło portfela'}</h2>
      <form id="mw-pass" class="form" autocomplete="off">
        ${restore ? `<label>Fraza odzyskiwania (12 lub 24 słowa, oddzielone spacją)
          <textarea id="mw-phrase" rows="3" class="mono" autocapitalize="none" spellcheck="false" required></textarea></label>
          <label class="chk"><input type="checkbox" id="mw-r-test" ${f.testnet ? 'checked' : ''}> Sieć testowa</label>` : ''}
        <label>Hasło portfela (min. 10 znaków) <input type="password" id="mw-p1" autocomplete="new-password" minlength="10" required></label>
        <label>Powtórz hasło <input type="password" id="mw-p2" autocomplete="new-password" required></label>
        <p class="muted small">Hasło szyfruje frazę na tym urządzeniu. Nie da się go odzyskać – w razie zapomnienia odtworzysz portfel z frazy.</p>
        <p id="mw-error" class="error" hidden></p>
        <div class="btn-row"><button type="button" class="btn" data-mw="cancel">Anuluj</button><button class="btn primary" type="submit" id="mw-finish">${restore ? 'Odtwórz portfel' : 'Utwórz portfel'}</button></div>
      </form></div>`;
  }
}

async function finishFlow() {
  const err = $('#mw-error');
  const fail = (m) => { err.textContent = m; err.hidden = false; };
  const p1 = $('#mw-p1').value, p2 = $('#mw-p2').value;
  let mnemonic = mw.flow.mnemonic;
  let testnet = mw.flow.testnet;
  if (mw.flow.step === 'restore') {
    mnemonic = WalletLib.normalizeMnemonic($('#mw-phrase').value);
    testnet = $('#mw-r-test').checked;
    const n = mnemonic.split(' ').length;
    if (![12, 15, 18, 21, 24].includes(n)) return fail(`Fraza ma ${n} słów – powinna mieć 12 lub 24.`);
    const bad = mnemonic.split(' ').filter((w) => !WalletLib.isWord(w));
    if (bad.length) return fail(`Nieznane słowa: ${bad.slice(0, 3).join(', ')}. Sprawdź pisownię.`);
    if (!WalletLib.isValidMnemonic(mnemonic)) return fail('Fraza ma błędną sumę kontrolną – sprawdź kolejność i pisownię słów.');
  }
  if (p1.length < 10) return fail('Hasło musi mieć co najmniej 10 znaków.');
  if (p1 !== p2) return fail('Hasła nie są takie same.');
  const btn = $('#mw-finish');
  btn.disabled = true;
  btn.textContent = 'Szyfruję…';
  try {
    await createVault(mnemonic, p1, testnet);
    mw.flow = null;
    renderMyWallet();
    toast('Portfel gotowy! Pobieram salda…');
    refreshOwnBalances();
  } catch (e) {
    fail('Nie udało się utworzyć portfela: ' + e.message);
    btn.disabled = false;
  }
}

/* ---------- Odbiór ---------- */
function openOwnReceive(asset) {
  const n = OWN[asset];
  const t = mw.vault.testnet;
  showReceive({
    title: `Odbierz ${n.symbol}${t ? ' (testnet)' : ''}`,
    address: ownAddr(asset),
    uri: n.uri,
    explorer: n.addrUrl(ownAddr(asset), t),
    warn: `Wysyłaj na ten adres wyłącznie ${n.symbol} w sieci ${n.net(t)}. ${asset === 'bnb' ? 'Przy wypłacie z giełdy wybierz sieć BSC / BEP-20.' : ''} Inne monety lub sieci mogą przepaść.`,
  });
}

/* ---------- Wysyłka ---------- */
function toSats(str) {
  if (!/^\d+(\.\d{1,8})?$/.test(str)) return null;
  const [i, f = ''] = str.split('.');
  return Number(i) * 1e8 + Number((f + '00000000').slice(0, 8));
}

async function openSend(asset) {
  const n = OWN[asset];
  const t = mw.vault.testnet;
  mw.send = { asset, prepared: null };
  $('#sd-title').textContent = `Wyślij ${n.symbol}${t ? ' (testnet)' : ''}`;
  $('#sd-net').textContent = `Sieć: ${n.net(t)} · z adresu ${shortAddr(ownAddr(asset))}`;
  $('#sd-to').value = '';
  $('#sd-amount').value = '';
  $('#sd-max').checked = false;
  $('#sd-unit').textContent = n.symbol;
  $('#sd-pass').value = '';
  $('#sd-error').hidden = true;
  $('#sd-preview').innerHTML = '';
  $('#sd-step2').hidden = true;
  $('#sd-check').hidden = false;
  $('#sd-done').hidden = true;
  $('#sd-form').hidden = false;
  $('#sd-fee-row').hidden = n.kind !== 'btc';
  $('#sd-avail').textContent = ownBal(asset)?.v != null ? `Dostępne: ${fmtNum(ownBal(asset).v)} ${n.symbol}` : '';
  $('#send-dialog').showModal();
  if (n.kind === 'btc') {
    $('#sd-fee').innerHTML = '<option>Pobieram opłaty…</option>';
    try {
      const f = await getJSON(`${n.api(t)}/v1/fees/recommended`);
      mw.send.fees = f;
      $('#sd-fee').innerHTML = `
        <option value="${f.hourFee}">Wolno (~1 godz.) – ${f.hourFee} sat/vB</option>
        <option value="${f.halfHourFee}" selected>Normalnie (~30 min) – ${f.halfHourFee} sat/vB</option>
        <option value="${f.fastestFee}">Szybko (~10 min) – ${f.fastestFee} sat/vB</option>`;
    } catch {
      $('#sd-fee').innerHTML = '<option value="5">Nie udało się pobrać – 5 sat/vB</option>';
    }
  }
}

function sendInvalidate() {
  if (!mw.send) return;
  mw.send.prepared = null;
  $('#sd-step2').hidden = true;
  $('#sd-check').hidden = false;
  $('#sd-preview').innerHTML = '';
}

async function checkSend() {
  const { asset } = mw.send;
  const n = OWN[asset];
  const t = mw.vault.testnet;
  const err = $('#sd-error');
  const fail = (m) => { err.textContent = m; err.hidden = false; };
  err.hidden = true;
  const to = $('#sd-to').value.trim();
  const sendAll = $('#sd-max').checked;
  const amountStr = $('#sd-amount').value.trim().replace(',', '.');
  const price = t ? null : state.byId.get(n.coinId)?.current_price;
  const btn = $('#sd-check');
  btn.disabled = true;
  btn.textContent = 'Sprawdzam…';
  try {
    if (n.kind === 'btc') {
      if (!WalletLib.isValidBtcAddress(to, t)) throw new Error(`To nie jest poprawny adres ${t ? 'Bitcoin Testnet (tb1…)' : 'Bitcoin'}. Sprawdź każdy znak.`);
      const sats = sendAll ? 0 : toSats(amountStr);
      if (!sendAll && !(sats > 0)) throw new Error('Podaj kwotę (maks. 8 miejsc po przecinku).');
      const utxos = await getJSON(`${n.api(t)}/address/${ownAddr(asset)}/utxo`);
      if (!utxos.length) throw new Error('Brak środków na tym adresie.');
      const feeRate = Number($('#sd-fee').value) || 5;
      let est;
      try {
        est = WalletLib.buildBtcTx({ fromAddress: ownAddr(asset), testnet: t, utxos, to, amountSats: sats, feeRate, sendAll });
      } catch (e) {
        throw new Error(e.message === 'INSUFFICIENT' ? 'Za mało środków na kwotę razem z opłatą sieciową.' : e.message === 'SELF_SEND' ? 'To jest Twój własny adres.' : 'Nie udało się przygotować transakcji: ' + e.message);
      }
      mw.send.prepared = { kind: 'btc', to, utxos, feeRate, sats, sendAll, est };
      const amt = est.amount / 1e8, fee = est.fee / 1e8;
      $('#sd-preview').innerHTML = previewHtml(n, to, amt, fee, price, `${feeRate} sat/vB`);
    } else {
      if (!WalletLib.isValidEvmAddress(to)) throw new Error('To nie jest poprawny adres (0x… 40 znaków). Sprawdź każdy znak.');
      if (!sendAll && !/^\d+(\.\d{1,18})?$/.test(amountStr)) throw new Error('Podaj kwotę.');
      let prep;
      try {
        prep = await WalletLib.evmPrepare({ rpc: n.rpc(t), chainId: n.chainId(t), from: ownAddr(asset), to, amount: amountStr || '0', sendAll });
      } catch (e) {
        throw new Error(e.message === 'INSUFFICIENT' ? `Za mało środków na kwotę razem z opłatą sieciową (maks. opłata ${e.maxFee || '?'} ${n.symbol}).`
          : e.message === 'SELF_SEND' ? 'To jest Twój własny adres.' : 'Nie udało się połączyć z siecią: ' + (e.shortMessage || e.message));
      }
      mw.send.prepared = { kind: 'evm', prep };
      $('#sd-preview').innerHTML = previewHtml(n, WalletLib.checksumAddress(to), Number(prep.value), Number(prep.maxFee), price, 'maks.');
    }
    $('#sd-step2').hidden = false;
    $('#sd-check').hidden = true;
    $('#sd-pass').focus();
  } catch (e) {
    fail(e.message);
  } finally {
    btn.disabled = false;
    btn.textContent = 'Sprawdź i oblicz opłatę';
  }
}

function previewHtml(n, to, amount, fee, price, feeNote) {
  const f = (v) => (price != null ? ` <span class="muted">(${fmtMoney(v * price, { digits: 2 })})</span>` : '');
  return `<div class="summary">
    <div><span>Odbiorca</span><b class="mono addr-inline">${esc(to)}</b></div>
    <div><span>Kwota</span><b>${fmtNum(amount)} ${n.symbol}${f(amount)}</b></div>
    <div><span>Opłata sieciowa (${esc(feeNote)})</span><b>${fmtNum(fee)} ${n.symbol}${f(fee)}</b></div>
    <div><span>Razem</span><b>${fmtNum(amount + fee)} ${n.symbol}${f(amount + fee)}</b></div>
  </div>
  <p class="warn-box small">Sprawdź adres odbiorcy znak po znaku (zwłaszcza początek i koniec). Transakcji w blockchainie <b>nie da się cofnąć</b>.</p>`;
}

async function doSend() {
  const { asset, prepared } = mw.send;
  const n = OWN[asset];
  const t = mw.vault.testnet;
  const err = $('#sd-error');
  err.hidden = true;
  if (!prepared) return;
  const btn = $('#sd-send');
  btn.disabled = true;
  btn.textContent = 'Podpisuję…';
  let mnemonic = null;
  try {
    mnemonic = await decryptSecret($('#sd-pass').value);
    let txid;
    if (prepared.kind === 'btc') {
      const p = prepared;
      const signed = WalletLib.buildBtcTx({ mnemonic, fromAddress: ownAddr(asset), testnet: t, utxos: p.utxos, to: p.to, amountSats: p.sats, feeRate: p.feeRate, sendAll: p.sendAll, sign: true });
      if (signed.amount !== p.est.amount || signed.fee !== p.est.fee) throw new Error('Kwota lub opłata zmieniły się – sprawdź ponownie.');
      btn.textContent = 'Wysyłam…';
      const res = await fetch(`${n.api(t)}/tx`, { method: 'POST', body: signed.hex });
      const text = (await res.text()).trim();
      if (!res.ok) throw new Error('Sieć odrzuciła transakcję: ' + text.slice(0, 160));
      if (text !== signed.txid) console.warn('txid mismatch', text, signed.txid);
      txid = signed.txid;
    } else {
      btn.textContent = 'Wysyłam…';
      txid = await WalletLib.evmSend({ mnemonic, rpc: n.rpc(t), chainId: n.chainId(t), prepared: prepared.prep });
    }
    mnemonic = null;
    $('#sd-form').hidden = true;
    $('#sd-done').hidden = false;
    $('#sd-done').innerHTML = `<p class="up"><b>✓ Transakcja wysłana!</b></p>
      <p class="muted small">Potwierdzenie w sieci może potrwać od kilkunastu sekund do kilkudziesięciu minut.</p>
      <div class="addr mono">${esc(txid)}</div>
      <div class="btn-row"><a class="btn primary" href="${esc(n.txUrl(txid, t))}" target="_blank" rel="noopener noreferrer">Zobacz w eksploratorze ↗</a></div>`;
    mw.send.prepared = null;
    setTimeout(refreshOwnBalances, 4000);
  } catch (e) {
    err.textContent = e.shortMessage || e.message;
    err.hidden = false;
  } finally {
    mnemonic = null;
    btn.disabled = false;
    btn.textContent = 'Wyślij teraz';
  }
}

/* ---------- Pozostałe akcje ---------- */
async function askPassword(title, extraHtml = '') {
  const ok = await confirmDialog({
    title,
    html: `${extraHtml}<label class="form-label">Hasło portfela <input type="password" id="mw-ask" autocomplete="current-password"></label>`,
    okText: 'Dalej',
  });
  return ok ? $('#mw-ask').value : null;
}

async function mwAction(action, el) {
  if (action === 'create') {
    mw.flow = { step: 'show', mnemonic: WalletLib.newMnemonic(), testnet: $('#mw-test-choice')?.checked };
  } else if (action === 'restore') {
    mw.flow = { step: 'restore', testnet: $('#mw-test-choice')?.checked };
  } else if (action === 'cancel') {
    mw.flow = null;
  } else if (action === 'to-verify') {
    if (!$('#mw-saved').checked) return toast('Najpierw zapisz frazę i zaznacz potwierdzenie.');
    const idx = [...Array(12).keys()].sort(() => crypto.getRandomValues(new Uint32Array(1))[0] / 2 ** 32 - 0.5).slice(0, 3).sort((a, b) => a - b);
    mw.flow.step = 'verify';
    mw.flow.check = idx;
  } else if (action === 'back-show') {
    mw.flow.step = 'show';
  } else if (action === 'receive') {
    return openOwnReceive(el.dataset.asset);
  } else if (action === 'send') {
    return openSend(el.dataset.asset);
  } else if (action === 'refresh') {
    return refreshOwnBalances();
  } else if (action === 'network') {
    mw.vault.testnet = !mw.vault.testnet;
    saveVault();
    toast(mw.vault.testnet ? 'Przełączono na sieć testową.' : 'Przełączono na prawdziwą sieć.');
    refreshOwnBalances();
  } else if (action === 'reveal') {
    const pw = await askPassword('Pokaż frazę odzyskiwania', '<p class="warn-box small">Upewnij się, że nikt nie patrzy na ekran i nikt Cię nie nagrywa.</p>');
    if (pw == null) return;
    try {
      const m = await decryptSecret(pw);
      await confirmDialog({ title: 'Twoja fraza odzyskiwania', html: `<ol class="seed-grid">${m.split(' ').map((w) => `<li>${esc(w)}</li>`).join('')}</ol><p class="muted small">Zamknij to okno, gdy skończysz.</p>`, okText: 'Zamknij' });
    } catch (e) {
      toast(e.message);
    }
    return;
  } else if (action === 'remove') {
    const pw = await askPassword('Usunąć portfel z tego urządzenia?', '<p class="warn-box small">Środki zostają w blockchainie, ale bez <b>zapisanej frazy</b> stracisz do nich dostęp na zawsze. Kontynuuj tylko, jeśli masz frazę.</p>');
    if (pw == null) return;
    try {
      await decryptSecret(pw);
      localStorage.removeItem(VAULT_KEY);
      mw.vault = null;
      toast('Portfel usunięty z tego urządzenia.');
      renderDashboard();
    } catch (e) {
      toast(e.message);
      return;
    }
  }
  renderMyWallet();
}

function bindMyWallet() {
  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-mw]');
    if (el) mwAction(el.dataset.mw, el);
  });
  document.addEventListener('submit', (e) => {
    if (e.target.id === 'mw-verify') {
      e.preventDefault();
      const wrong = [...e.target.querySelectorAll('input[data-idx]')].filter((i) => i.value.trim().toLowerCase() !== mw.flow.mnemonic.split(' ')[+i.dataset.idx]);
      if (wrong.length) {
        $('#mw-error').textContent = 'Nie zgadza się. Sprawdź zapisane słowa (możesz wrócić i zobaczyć frazę jeszcze raz).';
        $('#mw-error').hidden = false;
        return;
      }
      mw.flow.step = 'password';
      renderMyWallet();
    } else if (e.target.id === 'mw-pass') {
      e.preventDefault();
      finishFlow();
    }
  });
  $('#sd-check').addEventListener('click', checkSend);
  $('#sd-send').addEventListener('click', doSend);
  $('#sd-close').addEventListener('click', () => $('#send-dialog').close());
  ['#sd-to', '#sd-amount', '#sd-fee'].forEach((s) => $(s).addEventListener('input', sendInvalidate));
  $('#sd-max').addEventListener('change', (e) => {
    $('#sd-amount').disabled = e.target.checked;
    if (e.target.checked) $('#sd-amount').value = '';
    sendInvalidate();
  });
  $('#send-dialog').addEventListener('close', () => { $('#sd-pass').value = ''; mw.send = null; });
}
