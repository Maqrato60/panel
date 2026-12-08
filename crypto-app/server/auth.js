'use strict';
/* Konta użytkowników: hasła (scrypt), sesje, limit prób, szyfrowanie sekretów.
 *
 * Klucz szyfrujący sekrety użytkownika (np. klucze API giełdy) jest wyprowadzany
 * z jego hasła i istnieje tylko w pamięci, dopóki trwa sesja. Na dysku leżą
 * wyłącznie zaszyfrowane dane – bez hasła nie da się ich odczytać. */
const crypto = require('crypto');
const { promisify } = require('util');
const store = require('./store');

const scrypt = promisify(crypto.scrypt);
const SCRYPT = { N: 32768, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
const SESSION_TTL = 30 * 24 * 3600 * 1000;
const IDLE_TTL = 7 * 24 * 3600 * 1000;

const sessions = new Map(); // token -> { userId, encKey, created, lastSeen }
const failures = new Map(); // klucz -> { count, until }

const normEmail = (e) => String(e || '').trim().toLowerCase();
const validEmail = (e) => /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,}$/.test(e) && e.length <= 254;

class HttpError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

async function hashPassword(password, salt) {
  return (await scrypt(password, salt, 64, SCRYPT)).toString('hex');
}
async function deriveEncKey(password, encSalt) {
  return scrypt(password, Buffer.from(encSalt, 'hex'), 32, SCRYPT);
}

function checkPassword(pw) {
  if (typeof pw !== 'string' || pw.length < 10) throw new HttpError(400, 'Hasło musi mieć co najmniej 10 znaków.');
  if (pw.length > 200) throw new HttpError(400, 'Hasło jest za długie.');
}

/* ---------- limit nieudanych prób logowania ---------- */
function limited(key) {
  const f = failures.get(key);
  return f && f.until > Date.now() && f.count >= (key.startsWith('ip:') ? 20 : 5);
}
function fail(key) {
  const f = failures.get(key);
  if (!f || f.until < Date.now()) failures.set(key, { count: 1, until: Date.now() + 15 * 60_000 });
  else f.count++;
}

/* ---------- sesje ---------- */
function newSession(userId, encKey) {
  const token = crypto.randomBytes(32).toString('base64url');
  sessions.set(token, { userId, encKey, created: Date.now(), lastSeen: Date.now() });
  return token;
}
function getSession(token) {
  const s = token && sessions.get(token);
  if (!s) return null;
  const now = Date.now();
  if (now - s.created > SESSION_TTL || now - s.lastSeen > IDLE_TTL || !store.getUser(s.userId)) {
    sessions.delete(token);
    return null;
  }
  s.lastSeen = now;
  return s;
}
function endSession(token) {
  sessions.delete(token);
}
function endUserSessions(userId, exceptToken) {
  for (const [t, s] of sessions) if (s.userId === userId && t !== exceptToken) sessions.delete(t);
}
setInterval(() => { for (const t of sessions.keys()) getSession(t); }, 3600_000).unref();

/* ---------- operacje na kontach ---------- */
async function register(emailRaw, password, ip) {
  const email = normEmail(emailRaw);
  if (!validEmail(email)) throw new HttpError(400, 'Podaj poprawny adres e-mail.');
  checkPassword(password);
  if (limited('ip:' + ip)) throw new HttpError(429, 'Za dużo prób. Spróbuj ponownie za kilkanaście minut.');
  if (store.findByEmail(email)) {
    fail('ip:' + ip);
    throw new HttpError(409, 'Konto z tym adresem już istnieje – zaloguj się.');
  }
  const salt = crypto.randomBytes(16).toString('hex');
  const encSalt = crypto.randomBytes(16).toString('hex');
  const user = store.createUser({ email, salt, encSalt, hash: await hashPassword(password, salt) });
  const encKey = await deriveEncKey(password, encSalt);
  return { user, token: newSession(user.id, encKey) };
}

async function verify(user, password) {
  const hash = Buffer.from(await hashPassword(String(password || ''), user.salt), 'hex');
  return crypto.timingSafeEqual(hash, Buffer.from(user.hash, 'hex'));
}

async function login(emailRaw, password, ip) {
  const email = normEmail(emailRaw);
  if (limited('ip:' + ip) || limited('em:' + email)) {
    throw new HttpError(429, 'Za dużo nieudanych prób. Spróbuj ponownie za 15 minut.');
  }
  const user = store.findByEmail(email);
  // przy nieistniejącym koncie i tak liczymy scrypt – podobny czas odpowiedzi
  const ok = user ? await verify(user, password) : (await hashPassword(String(password || ''), 'x'.repeat(32)), false);
  if (!ok) {
    fail('ip:' + ip);
    fail('em:' + email);
    throw new HttpError(401, 'Nieprawidłowy e-mail lub hasło.');
  }
  failures.delete('em:' + email);
  const encKey = await deriveEncKey(password, user.encSalt);
  return { user, token: newSession(user.id, encKey) };
}

/* ---------- szyfrowanie sekretów (AES-256-GCM) ---------- */
function encrypt(obj, key) {
  const iv = crypto.randomBytes(12);
  const c = crypto.createCipheriv('aes-256-gcm', key, iv);
  const ct = Buffer.concat([c.update(JSON.stringify(obj), 'utf8'), c.final()]);
  return { v: 1, iv: iv.toString('base64'), tag: c.getAuthTag().toString('base64'), ct: ct.toString('base64') };
}
function decrypt(box, key) {
  const d = crypto.createDecipheriv('aes-256-gcm', key, Buffer.from(box.iv, 'base64'));
  d.setAuthTag(Buffer.from(box.tag, 'base64'));
  return JSON.parse(Buffer.concat([d.update(Buffer.from(box.ct, 'base64')), d.final()]).toString('utf8'));
}

async function changePassword(session, token, oldPw, newPw) {
  const user = store.getUser(session.userId);
  if (!(await verify(user, oldPw))) throw new HttpError(401, 'Obecne hasło jest nieprawidłowe.');
  checkPassword(newPw);
  const ud = store.getUserData(user.id);
  const secrets = ud.exchange ? decrypt(ud.exchange, session.encKey) : null;
  const salt = crypto.randomBytes(16).toString('hex');
  const encSalt = crypto.randomBytes(16).toString('hex');
  const encKey = await deriveEncKey(newPw, encSalt);
  store.updateUser(user.id, { salt, encSalt, hash: await hashPassword(newPw, salt) });
  if (secrets) {
    ud.exchange = encrypt(secrets, encKey);
    store.saveUserData(user.id, ud);
  }
  session.encKey = encKey;
  endUserSessions(user.id, token); // wyloguj inne urządzenia
}

async function deleteAccount(session, password) {
  const user = store.getUser(session.userId);
  if (!(await verify(user, password))) throw new HttpError(401, 'Nieprawidłowe hasło.');
  endUserSessions(user.id);
  store.deleteUser(user.id);
}

module.exports = {
  HttpError, register, login, getSession, endSession, changePassword, deleteAccount, encrypt, decrypt,
};
