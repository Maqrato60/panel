'use strict';

/* =========================================================
 * Konta użytkowników i synchronizacja danych z serwerem.
 * Konto jest opcjonalne – bez logowania aplikacja działa lokalnie.
 * ========================================================= */

const SYNC_KEY = 'kryptoportfel.sync';
const LOCAL_ONLY = ['tab', 'seenVersion', 'tradeMode'];

const account = {
  server: false,   // czy działa nasz serwer (start.bat / start.sh)
  email: null,
  sync: loadSync(),
  syncing: false,
  dirty: false,
  lastSync: null,
  syncError: null,
};

function loadSync() {
  try { return JSON.parse(localStorage.getItem(SYNC_KEY)) || { rev: null, email: null }; } catch { return { rev: null, email: null }; }
}
function storeSync() {
  localStorage.setItem(SYNC_KEY, JSON.stringify(account.sync));
}

async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(path, {
    method,
    credentials: 'same-origin',
    headers: { 'x-kp': '1', ...(body !== undefined ? { 'content-type': 'application/json' } : {}) },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* brak treści */ }
  if (!res.ok) {
    const err = new Error(data?.error || `Błąd serwera (${res.status})`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

/* ---------- Okno potwierdzenia (wspólne) ---------- */
function confirmDialog({ title, html, okText = 'Potwierdź', danger = false }) {
  return new Promise((resolve) => {
    const d = $('#confirm-dialog');
    $('#cf-title').textContent = title;
    $('#cf-body').innerHTML = html;
    const ok = $('#cf-ok');
    ok.textContent = okText;
    ok.className = 'btn ' + (danger ? 'sell' : 'primary');
    const done = (v) => { d.close(); resolve(v); };
    ok.onclick = () => done(true);
    $('#cf-cancel').onclick = () => done(false);
    d.onclose = () => resolve(false);
    d.showModal();
  });
}

/* ---------- Synchronizacja ---------- */
function syncPayload() {
  const d = { ...state.data };
  LOCAL_ONLY.forEach((k) => delete d[k]);
  return d;
}
function applyServerData(data) {
  const keep = Object.fromEntries(LOCAL_ONLY.map((k) => [k, state.data[k]]));
  state.data = migrate({ ...data, ...keep });
  localStorage.setItem(STORE_KEY, JSON.stringify(state.data));
  $('#currency').value = state.data.currency;
}

let pushTimer = null;
function onDataSaved() {
  if (!account.email) return;
  account.dirty = true;
  clearTimeout(pushTimer);
  pushTimer = setTimeout(pushSync, 1500);
}

async function pushSync() {
  if (!account.email || account.syncing || !account.dirty) return;
  account.syncing = true;
  account.dirty = false;
  try {
    const r = await api('/api/data', { method: 'PUT', body: { rev: account.sync.rev ?? 0, data: syncPayload() } });
    account.sync.rev = r.rev;
    account.lastSync = Date.now();
    account.syncError = null;
    storeSync();
  } catch (e) {
    if (e.status === 409 && e.data) {
      applyServerData(e.data.data || {});
      account.sync.rev = e.data.rev;
      storeSync();
      renderAll();
      toast('Dane zostały zmienione na innym urządzeniu – wczytano najnowszą wersję.');
    } else if (e.status === 401) {
      handleLoggedOut();
    } else {
      account.dirty = true;
      account.syncError = e.message;
    }
  } finally {
    account.syncing = false;
    renderAccount();
  }
}

async function pullSync({ afterLogin = false } = {}) {
  const r = await api('/api/data');
  if (r.data == null) {
    // nowe konto – wyślij to, co jest na tym urządzeniu
    account.sync = { rev: r.rev, email: account.email };
    account.dirty = true;
    storeSync();
    await pushSync();
    return;
  }
  const localIsGuest = afterLogin && account.sync.email !== account.email;
  if (localIsGuest && (state.data.transactions.length || state.data.wallets.length || state.data.orders.length)) {
    localStorage.setItem('kryptoportfel.guest-backup', JSON.stringify(state.data));
    toast('Wczytano dane z konta. Dane sprzed zalogowania zapisano jako kopię (Ustawienia → Dane).');
  }
  if (r.rev !== account.sync.rev || localIsGuest) {
    applyServerData(r.data);
  }
  account.sync = { rev: r.rev, email: account.email };
  account.lastSync = Date.now();
  storeSync();
  if (account.dirty) pushSync();
}

/* ---------- Logowanie ---------- */
async function initAccount() {
  try {
    const h = await api('/api/health');
    account.server = !!h?.accounts;
  } catch {
    account.server = false;
  }
  if (account.server) {
    try {
      const me = await api('/api/me');
      account.email = me.email;
      if (account.email) await pullSync();
    } catch (e) {
      account.syncError = e.message;
    }
  }
  renderAccount();
  return account.email;
}

function handleLoggedOut() {
  account.email = null;
  account.sync = { rev: null, email: null };
  storeSync();
  renderAccount();
}

async function doAuth(kind) {
  const err = $('#au-error');
  err.hidden = true;
  const email = $('#au-email').value.trim();
  const password = $('#au-pass').value;
  if (kind === 'register' && password !== $('#au-pass2').value) {
    err.textContent = 'Hasła nie są takie same.';
    err.hidden = false;
    return;
  }
  const btn = $('#au-submit');
  btn.disabled = true;
  btn.textContent = 'Chwileczkę…';
  try {
    const r = await api(kind === 'register' ? '/api/register' : '/api/login', { method: 'POST', body: { email, password } });
    account.email = r.email;
    $('#au-pass').value = '';
    $('#au-pass2').value = '';
    $('#auth-dialog').close();
    renderAccount();
    await pullSync({ afterLogin: true });
    renderAll();
    refreshExchange();
    toast(kind === 'register' ? `Utworzono konto ${r.email}. Dane będą się synchronizować.` : `Zalogowano jako ${r.email}.`);
  } catch (e) {
    err.textContent = e.message;
    err.hidden = false;
  } finally {
    btn.disabled = false;
    btn.textContent = kind === 'register' ? 'Utwórz konto' : 'Zaloguj się';
  }
}

async function logout() {
  const ok = await confirmDialog({
    title: 'Wylogować się?',
    html: '<p>Dane z konta zostaną usunięte z tego urządzenia (zostają bezpiecznie na serwerze). Portfel z kluczami na tym urządzeniu pozostaje nietknięty.</p>',
    okText: 'Wyloguj',
  });
  if (!ok) return;
  if (account.dirty) await pushSync();
  try { await api('/api/logout', { method: 'POST', body: {} }); } catch { /* i tak wylogowujemy lokalnie */ }
  localStorage.removeItem(STORE_KEY);
  handleLoggedOut();
  location.reload();
}

function openAuth(kind = 'login') {
  if (!account.server) {
    toast('Konta działają po uruchomieniu aplikacji przez start.bat / start.sh.');
    return;
  }
  setAuthKind(kind);
  $('#au-error').hidden = true;
  $('#auth-dialog').showModal();
  $('#au-email').focus();
}
function setAuthKind(kind) {
  $('#auth-dialog').dataset.kind = kind;
  $$('#au-tabs button').forEach((b) => b.classList.toggle('active', b.dataset.kind === kind));
  $('#au-pass2-row').hidden = kind !== 'register';
  $('#au-submit').textContent = kind === 'register' ? 'Utwórz konto' : 'Zaloguj się';
  $('#au-pass').autocomplete = kind === 'register' ? 'new-password' : 'current-password';
  $('#au-hint').hidden = kind !== 'register';
}

function renderAccount() {
  const btn = $('#account-btn');
  btn.hidden = !account.server;
  btn.textContent = account.email ? `👤 ${account.email.split('@')[0]}` : '👤 Zaloguj';
  btn.title = account.email ? `Zalogowano: ${account.email}` : 'Zaloguj się lub załóż konto';

  const box = $('#acc-box');
  if (!box) return;
  if (!account.server) {
    box.innerHTML = '<p class="muted small">Konta i synchronizacja działają, gdy aplikacja jest uruchomiona przez <b>start.bat</b> / <b>start.sh</b> (serwer KryptoPortfela).</p>';
    return;
  }
  if (!account.email) {
    box.innerHTML = `<p class="muted small">Załóż konto, aby synchronizować dane między urządzeniami i podłączyć giełdę Binance.</p>
      <div class="btn-row"><button class="btn primary" data-auth="login">Zaloguj się</button><button class="btn" data-auth="register">Załóż konto</button></div>`;
    return;
  }
  const st = account.syncError ? `<span class="down">błąd: ${esc(account.syncError)}</span>`
    : account.syncing ? 'synchronizuję…' : account.lastSync ? `zsynchronizowano ${esc(timeAgo(account.lastSync))}` : 'gotowe';
  box.innerHTML = `
    <div class="set-row"><span>Zalogowano</span><b>${esc(account.email)}</b></div>
    <div class="set-row"><span>Synchronizacja</span><span class="small">${st}</span></div>
    <div class="btn-row">
      <button class="btn" data-acc="pw">Zmień hasło</button>
      <button class="btn" data-acc="logout">Wyloguj</button>
      <button class="btn danger" data-acc="delete">Usuń konto</button>
    </div>
    <form id="pw-form" class="form" hidden>
      <label>Obecne hasło <input type="password" id="pw-old" autocomplete="current-password" required></label>
      <label>Nowe hasło (min. 10 znaków) <input type="password" id="pw-new" autocomplete="new-password" minlength="10" required></label>
      <p id="pw-error" class="error" hidden></p>
      <button class="btn primary" type="submit">Zapisz nowe hasło</button>
    </form>`;
}

async function accountAction(action) {
  if (action === 'logout') return logout();
  if (action === 'pw') {
    const f = $('#pw-form');
    f.hidden = !f.hidden;
    f.onsubmit = async (e) => {
      e.preventDefault();
      try {
        await api('/api/password', { method: 'POST', body: { oldPassword: $('#pw-old').value, newPassword: $('#pw-new').value } });
        f.hidden = true;
        toast('Hasło zmienione. Inne urządzenia zostały wylogowane.');
      } catch (ex) {
        $('#pw-error').textContent = ex.message;
        $('#pw-error').hidden = false;
      }
    };
    return;
  }
  if (action === 'delete') {
    const ok = await confirmDialog({
      title: 'Usunąć konto na zawsze?',
      html: `<p>Z serwera zostaną usunięte wszystkie dane konta i zapisane klucze Binance. Tej operacji nie można cofnąć.</p>
        <label class="form-label">Wpisz hasło, aby potwierdzić <input type="password" id="del-pass" autocomplete="current-password"></label>`,
      okText: 'Usuń konto', danger: true,
    });
    if (!ok) return;
    try {
      await api('/api/account/delete', { method: 'POST', body: { password: $('#del-pass').value } });
      localStorage.removeItem(STORE_KEY);
      handleLoggedOut();
      toast('Konto zostało usunięte.');
      setTimeout(() => location.reload(), 1200);
    } catch (e) {
      toast(e.message);
    }
  }
}

function bindAccount() {
  $('#account-btn').addEventListener('click', () => (account.email ? showView('settings') : openAuth('login')));
  $$('#au-tabs button').forEach((b) => b.addEventListener('click', () => setAuthKind(b.dataset.kind)));
  $('#auth-form').addEventListener('submit', (e) => { e.preventDefault(); doAuth($('#auth-dialog').dataset.kind); });
  $('#au-close').addEventListener('click', () => $('#auth-dialog').close());
  document.addEventListener('click', (e) => {
    const a = e.target.closest('[data-auth]');
    if (a) openAuth(a.dataset.auth);
    const b = e.target.closest('[data-acc]');
    if (b) accountAction(b.dataset.acc);
  });
  window.addEventListener('pagehide', () => {
    if (account.email && account.dirty) {
      // ostatnia próba wysłania zmian przy zamykaniu
      fetch('/api/data', { method: 'PUT', keepalive: true, credentials: 'same-origin', headers: { 'x-kp': '1', 'content-type': 'application/json' }, body: JSON.stringify({ rev: account.sync.rev ?? 0, data: syncPayload() }) }).catch(() => {});
    }
  });
}
