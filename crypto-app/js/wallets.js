'use strict';

/* =========================================================
 * Portfele: publiczne adresy (tylko do podglądu).
 * Saldo pobierane z publicznych API blockchainów, kod QR do odbioru.
 * Aplikacja NIGDY nie przechowuje kluczy prywatnych ani fraz seed.
 * ========================================================= */

async function esploraBalance(base, addr) {
  const d = await getJSON(`${base}/address/${encodeURIComponent(addr)}`);
  const c = d.chain_stats, m = d.mempool_stats;
  return {
    balance: (c.funded_txo_sum - c.spent_txo_sum + m.funded_txo_sum - m.spent_txo_sum) / 1e8,
    txCount: c.tx_count + m.tx_count,
  };
}
async function evmBalance(rpc, addr) {
  const d = await postJSON(rpc, { jsonrpc: '2.0', id: 1, method: 'eth_getBalance', params: [addr, 'latest'] });
  if (d.error) throw new Error(d.error.message || 'błąd RPC');
  return { balance: Number(BigInt(d.result)) / 1e18, txCount: null };
}
async function solanaBalance(rpc, addr) {
  const d = await postJSON(rpc, { jsonrpc: '2.0', id: 1, method: 'getBalance', params: [addr] });
  if (d.error) throw new Error(d.error.message || 'błąd RPC');
  return { balance: d.result.value / 1e9, txCount: null };
}
async function blockchairBalance(chain, addr) {
  const d = await getJSON(`https://api.blockchair.com/${chain}/dashboards/address/${encodeURIComponent(addr)}`);
  const a = d.data?.[addr]?.address;
  if (!a) throw new Error('brak danych adresu');
  return { balance: a.balance / 1e8, txCount: a.transaction_count ?? null };
}

const NETWORKS = {
  btc: {
    name: 'Bitcoin', symbol: 'BTC', coinId: 'bitcoin', uri: 'bitcoin', color: '#f7931a',
    re: /^(bc1[ac-hj-np-z02-9]{11,71}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})$/,
    explorer: (a) => `https://mempool.space/address/${a}`,
    fetch: (a) => esploraBalance('https://mempool.space/api', a),
  },
  eth: {
    name: 'Ethereum', symbol: 'ETH', coinId: 'ethereum', uri: 'ethereum', color: '#627eea',
    re: /^0x[0-9a-fA-F]{40}$/,
    explorer: (a) => `https://etherscan.io/address/${a}`,
    fetch: (a) => evmBalance('https://ethereum-rpc.publicnode.com', a),
  },
  bsc: {
    name: 'BNB Smart Chain', symbol: 'BNB', coinId: 'binancecoin', uri: null, color: '#f0b90b',
    re: /^0x[0-9a-fA-F]{40}$/,
    explorer: (a) => `https://bscscan.com/address/${a}`,
    fetch: (a) => evmBalance('https://bsc-rpc.publicnode.com', a),
  },
  sol: {
    name: 'Solana', symbol: 'SOL', coinId: 'solana', uri: 'solana', color: '#9945ff',
    re: /^[1-9A-HJ-NP-Za-km-z]{32,44}$/,
    explorer: (a) => `https://solscan.io/account/${a}`,
    fetch: (a) => solanaBalance('https://solana-rpc.publicnode.com', a),
  },
  ltc: {
    name: 'Litecoin', symbol: 'LTC', coinId: 'litecoin', uri: 'litecoin', color: '#345d9d',
    re: /^(ltc1[ac-hj-np-z02-9]{11,71}|[LM3][a-km-zA-HJ-NP-Z1-9]{26,33})$/,
    explorer: (a) => `https://litecoinspace.org/address/${a}`,
    fetch: (a) => esploraBalance('https://litecoinspace.org/api', a),
  },
  doge: {
    name: 'Dogecoin', symbol: 'DOGE', coinId: 'dogecoin', uri: 'dogecoin', color: '#c2a633',
    re: /^[DA9][1-9A-HJ-NP-Za-km-z]{25,34}$/,
    explorer: (a) => `https://blockchair.com/dogecoin/address/${a}`,
    fetch: (a) => blockchairBalance('dogecoin', a),
  },
};

function normalizeAddress(raw) {
  let a = raw.trim().replace(/^(bitcoin|ethereum|litecoin|dogecoin|solana):/i, '').split('?')[0];
  if (/^(bc1|ltc1)/i.test(a)) a = a.toLowerCase(); // bech32 – zawsze małe litery
  return a;
}

/** Rozpoznaje, czy wklejony tekst to sekret, którego NIE wolno tu wpisywać. */
function looksSecret(raw) {
  const s = raw.trim();
  const words = s.split(/\s+/).filter(Boolean);
  if (words.length >= 12 && words.every((w) => /^[a-z]+$/i.test(w))) return 'frazę odzyskiwania (seed)';
  if (/^(0x)?[0-9a-fA-F]{64}$/.test(s)) return 'klucz prywatny';
  if (/^[5KL][1-9A-HJ-NP-Za-km-z]{50,51}$/.test(s)) return 'klucz prywatny (WIF)';
  if (/^[xyzt]prv/i.test(s)) return 'prywatny klucz rozszerzony';
  if (/^[1-9A-HJ-NP-Za-km-z]{80,90}$/.test(s)) return 'klucz prywatny Solany';
  return null;
}

function detectNetworks(addr) {
  return Object.entries(NETWORKS).filter(([, n]) => n.re.test(addr)).map(([k]) => k);
}

function walletValue(w) {
  const net = NETWORKS[w.network];
  const price = state.byId.get(net?.coinId)?.current_price;
  return w.balance != null && price != null ? w.balance * price : null;
}

/* ---------- Pobieranie sald ---------- */
async function refreshWallet(w) {
  const net = NETWORKS[w.network];
  if (!net) return;
  try {
    const r = await net.fetch(w.address);
    Object.assign(w, { balance: r.balance, txCount: r.txCount, updatedAt: Date.now(), error: null });
  } catch (e) {
    w.error = e.name === 'AbortError' ? 'przekroczono czas' : e.message || 'błąd sieci';
    w.errorAt = Date.now();
  }
}

let walletsBusy = false;
async function refreshWallets(only) {
  if (walletsBusy) return;
  walletsBusy = true;
  $('#w-refresh-all').disabled = true;
  try {
    const list = state.data.wallets.filter((w) => !only || w.id === only);
    for (const w of list) {
      await refreshWallet(w);
      await new Promise((r) => setTimeout(r, 250)); // łagodnie dla darmowych API
    }
    saveData();
  } finally {
    walletsBusy = false;
    $('#w-refresh-all').disabled = false;
  }
  renderWallets();
  renderDashboard();
}

/* ---------- Widok ---------- */
const shortAddr = (a) => (a.length > 18 ? `${a.slice(0, 10)}…${a.slice(-6)}` : a);

function renderWallets() {
  const ws = state.data.wallets;
  const total = ws.reduce((s, w) => s + (walletValue(w) ?? 0), 0);
  $('#w-total').textContent = fmtMoney(total, { digits: 2 });
  $('#w-count').textContent = ws.length ? `${ws.length} ${ws.length === 1 ? 'adres' : ws.length < 5 ? 'adresy' : 'adresów'}` : 'brak adresów';

  $('#w-list').innerHTML = ws.map((w) => {
    const net = NETWORKS[w.network];
    const val = walletValue(w);
    const meta = [
      w.updatedAt ? `Saldo z ${timeAgo(w.updatedAt)}` : 'Saldo jeszcze nie pobrane',
      w.txCount != null ? `${w.txCount} transakcji` : null,
    ].filter(Boolean).join(' · ');
    return `<div class="wallet-card">
      <div class="w-head">
        <span class="net-badge" style="--c:${net.color}">${esc(net.symbol)}</span>
        <div class="grow">
          <div><b>${esc(w.label || net.name)}</b> <span class="muted small">${esc(net.name)}</span></div>
          <div class="mono muted small" title="${esc(w.address)}">${esc(shortAddr(w.address))}</div>
        </div>
        <div class="r">
          <div class="w-bal">${w.balance != null ? `${fmtNum(w.balance)} ${esc(net.symbol)}` : '–'}</div>
          <div class="muted">${val != null ? fmtMoney(val, { digits: 2 }) : ''}</div>
        </div>
      </div>
      <div class="w-meta">${esc(meta)}${w.error ? ` <span class="down">· Nie udało się odświeżyć: ${esc(w.error)}</span>` : ''}</div>
      <div class="w-actions">
        <button class="btn small primary" data-w-receive="${esc(w.id)}">⬇ Odbierz</button>
        <button class="btn small" data-w-copy="${esc(w.id)}">Kopiuj adres</button>
        <a class="btn small" href="${esc(net.explorer(w.address))}" target="_blank" rel="noopener noreferrer">Eksplorator ↗</a>
        <button class="btn small" data-w-refresh="${esc(w.id)}" title="Odśwież saldo">⟳</button>
        <label class="chk small"><input type="checkbox" data-w-include="${esc(w.id)}" ${w.include !== false ? 'checked' : ''}> wliczaj do portfela</label>
        <button class="del" data-w-del="${esc(w.id)}" title="Usuń adres">✕</button>
      </div>
    </div>`;
  }).join('');
  $('#w-empty').hidden = ws.length > 0;
}

function showReceive({ title, address, uri, explorer, warn }) {
  const qr = qrcode(0, 'M');
  qr.addData(uri ? `${uri}:${address}` : address);
  qr.make();
  $('#rc-qr').innerHTML = qr.createSvgTag({ cellSize: 6, margin: 3, scalable: true });
  $('#rc-title').textContent = title;
  $('#rc-addr').textContent = address;
  $('#rc-warn').textContent = warn;
  $('#rc-explorer').href = explorer;
  $('#rc-copy').dataset.addr = address;
  $('#receive-dialog').showModal();
}

function openReceive(id) {
  const w = state.data.wallets.find((x) => x.id === id);
  if (!w) return;
  const net = NETWORKS[w.network];
  showReceive({
    title: `Odbierz ${net.symbol} – ${w.label || net.name}`,
    address: w.address,
    uri: net.uri,
    explorer: net.explorer(w.address),
    warn: `Wysyłaj na ten adres wyłącznie ${net.symbol} w sieci ${net.name}. Inne monety lub sieci mogą przepaść bezpowrotnie.`,
  });
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    toast('Skopiowano adres do schowka.');
  } catch {
    prompt('Skopiuj adres:', text);
  }
}

function updateWalletHint() {
  const raw = $('#w-address').value;
  const hint = $('#w-hint');
  const secret = looksSecret(raw);
  if (secret) {
    hint.innerHTML = `<span class="down">⚠ To wygląda na ${esc(secret)}! Nigdy nie wpisuj go w żadnej aplikacji ani stronie. Wklej tylko adres publiczny.</span>`;
    return;
  }
  const addr = normalizeAddress(raw);
  if (!addr) { hint.textContent = ''; return; }
  const nets = detectNetworks(addr);
  if (!nets.length) { hint.innerHTML = '<span class="down">Nie rozpoznaję tego adresu.</span>'; return; }
  if (!nets.includes($('#w-network').value)) $('#w-network').value = nets[0];
  hint.innerHTML = `<span class="up">✓ Poprawny adres: ${nets.map((n) => esc(NETWORKS[n].name)).join(' / ')}</span>`;
}

function bindWallets() {
  $('#w-network').innerHTML = Object.entries(NETWORKS).map(([k, n]) => `<option value="${k}">${esc(n.name)} (${esc(n.symbol)})</option>`).join('');
  $('#w-address').addEventListener('input', updateWalletHint);
  $('#w-network').addEventListener('change', updateWalletHint);
  $('#w-refresh-all').addEventListener('click', () => refreshWallets());

  $('#wallet-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const err = $('#w-error');
    const fail = (m) => { err.textContent = m; err.hidden = false; };
    const raw = $('#w-address').value;
    if (looksSecret(raw)) {
      $('#w-address').value = '';
      updateWalletHint();
      return fail('Usunięto wklejony tekst – wyglądał na sekret (klucz prywatny lub frazę seed). Wklej adres publiczny.');
    }
    const address = normalizeAddress(raw);
    const network = $('#w-network').value;
    if (/^[xyzt]pub/i.test(address)) return fail('Klucze xpub nie są jeszcze obsługiwane – dodaj pojedyncze adresy.');
    if (!NETWORKS[network].re.test(address)) return fail(`To nie jest poprawny adres sieci ${NETWORKS[network].name}.`);
    if (state.data.wallets.some((w) => w.network === network && w.address === address)) return fail('Ten adres jest już dodany.');
    err.hidden = true;
    const w = { id: uid(), network, address, label: $('#w-label').value.trim(), include: $('#w-include').checked, balance: null, created: Date.now() };
    state.data.wallets.push(w);
    saveData();
    $('#w-address').value = '';
    $('#w-label').value = '';
    $('#w-hint').textContent = '';
    renderWallets();
    toast(`Dodano adres ${NETWORKS[network].symbol}. Pobieram saldo…`);
    if (!state.byId.has(NETWORKS[network].coinId)) loadMarket();
    await refreshWallets(w.id);
  });

  $('#rc-copy').addEventListener('click', (e) => copyText(e.currentTarget.dataset.addr));
  $('#rc-close').addEventListener('click', () => $('#receive-dialog').close());
}

function handleWalletClick(e) {
  const t = (attr) => e.target.closest(`[${attr}]`)?.getAttribute(attr);
  let id;
  if ((id = t('data-w-receive'))) openReceive(id);
  else if ((id = t('data-w-copy'))) copyText(state.data.wallets.find((w) => w.id === id)?.address || '');
  else if ((id = t('data-w-refresh'))) refreshWallets(id);
  else if ((id = t('data-w-del'))) {
    if (!confirm('Usunąć ten adres z aplikacji? (Środki na blockchainie pozostają nietknięte.)')) return true;
    state.data.wallets = state.data.wallets.filter((w) => w.id !== id);
    saveData();
    renderWallets();
    renderDashboard();
  } else return false;
  return true;
}
