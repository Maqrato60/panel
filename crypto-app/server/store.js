'use strict';
/* Proste, trwałe przechowywanie w plikach JSON (bez zewnętrznych zależności).
 * Zapis atomowy: najpierw plik tymczasowy, potem zmiana nazwy. */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const DATA_DIR = path.resolve(process.env.KP_DATA_DIR || path.join(__dirname, '..', 'data'));
fs.mkdirSync(DATA_DIR, { recursive: true, mode: 0o700 });

const USERS_FILE = path.join(DATA_DIR, 'users.json');

function readJSON(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'));
  } catch (e) {
    if (e.code === 'ENOENT') return fallback;
    throw e;
  }
}
function writeJSON(file, obj) {
  const tmp = `${file}.${process.pid}.${crypto.randomBytes(4).toString('hex')}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(obj), { mode: 0o600 });
  fs.renameSync(tmp, file);
}

let users = readJSON(USERS_FILE, { users: {} });

const userFile = (id) => {
  if (!/^[a-f0-9]{24}$/.test(id)) throw new Error('bad user id');
  return path.join(DATA_DIR, `user-${id}.json`);
};

module.exports = {
  DATA_DIR,
  findByEmail(email) {
    return Object.values(users.users).find((u) => u.email === email) || null;
  },
  getUser(id) {
    return users.users[id] || null;
  },
  createUser(fields) {
    const id = crypto.randomBytes(12).toString('hex');
    users.users[id] = { id, created: Date.now(), ...fields };
    writeJSON(USERS_FILE, users);
    writeJSON(userFile(id), { rev: 0, data: null, exchange: null, exchangeMeta: null });
    return users.users[id];
  },
  updateUser(id, fields) {
    Object.assign(users.users[id], fields);
    writeJSON(USERS_FILE, users);
  },
  deleteUser(id) {
    delete users.users[id];
    writeJSON(USERS_FILE, users);
    try { fs.unlinkSync(userFile(id)); } catch { /* już nie ma */ }
  },
  getUserData(id) {
    return readJSON(userFile(id), { rev: 0, data: null, exchange: null, exchangeMeta: null });
  },
  saveUserData(id, obj) {
    writeJSON(userFile(id), obj);
  },
};
