// Konta, sesje i quizy w jednym pliku JSON (zapis atomowy).
import { createHash, randomBytes, scrypt, timingSafeEqual } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { promisify } from 'node:util';

const scryptAsync = promisify(scrypt);
const SESSION_MS = 30 * 24 * 3600_000;
export const TIMES = [10, 20, 30, 60];
const MAX_QUIZZES = 200;

export class InputError extends Error {}

const sha = (s) => createHash('sha256').update(s).digest('hex');
const text = (v, max, label) => {
  const s = typeof v === 'string' ? v.normalize('NFC').trim() : '';
  if (!s) throw new InputError(`${label}: wpisz treść.`);
  if (s.length > max) throw new InputError(`${label}: najwyżej ${max} znaków.`);
  return s;
};

export function cleanQuiz(raw) {
  const title = text(raw?.title, 80, 'Tytuł');
  if (!Array.isArray(raw.questions) || !raw.questions.length) throw new InputError('Dodaj przynajmniej jedno pytanie.');
  if (raw.questions.length > 50) throw new InputError('Quiz może mieć najwyżej 50 pytań.');
  const questions = raw.questions.map((q, i) => {
    const label = `Pytanie ${i + 1}`;
    const filled = (Array.isArray(q?.answers) ? q.answers : []).filter((a) => typeof a?.text === 'string' && a.text.trim());
    if (filled.length < 2 || filled.length > 4) throw new InputError(`${label}: wpisz od 2 do 4 odpowiedzi.`);
    const answers = filled.map((a) => ({ text: text(a.text, 80, `${label}, odpowiedź`), correct: a.correct === true }));
    if (!answers.some((a) => a.correct)) throw new InputError(`${label}: zaznacz prawidłową odpowiedź.`);
    if (answers.every((a) => a.correct)) throw new InputError(`${label}: przynajmniej jedna odpowiedź musi być błędna.`);
    return { text: text(q.text, 200, label), time: TIMES.includes(q.time) ? q.time : 20, answers };
  });
  return { title, questions };
}

export class Store {
  constructor(file) {
    this.file = file;
    this.data = { users: [], sessions: {}, quizzes: [] };
    try {
      this.data = JSON.parse(readFileSync(file, 'utf8'));
    } catch (e) {
      if (e.code !== 'ENOENT') throw e;
    }
  }

  save() {
    mkdirSync(dirname(this.file), { recursive: true });
    const tmp = `${this.file}.tmp`;
    writeFileSync(tmp, JSON.stringify(this.data), { mode: 0o600 });
    renameSync(tmp, this.file);
  }

  findUser(login) {
    const key = String(login).toLocaleLowerCase('pl');
    return this.data.users.find((u) => u.login.toLocaleLowerCase('pl') === key);
  }

  async register(login, password) {
    if (typeof login !== 'string' || !/^[\p{L}\p{N}_-]{3,20}$/u.test(login)) throw new InputError('Login: 3–20 liter, cyfr, „_” lub „-”.');
    if (typeof password !== 'string' || password.length < 8 || password.length > 200) throw new InputError('Hasło musi mieć przynajmniej 8 znaków.');
    const salt = randomBytes(16).toString('hex');
    const hash = (await scryptAsync(password, salt, 32)).toString('hex');
    if (this.findUser(login)) throw new InputError('Ten login jest zajęty.');
    const user = { id: randomBytes(8).toString('hex'), login, salt, hash };
    this.data.users.push(user);
    return this.openSession(user);
  }

  async login(login, password) {
    const user = this.findUser(login);
    const got = await scryptAsync(String(password ?? '').slice(0, 200), user?.salt ?? 'brak', 32);
    if (!user || !timingSafeEqual(got, Buffer.from(user.hash, 'hex'))) throw new InputError('Zły login lub hasło.');
    return this.openSession(user);
  }

  openSession(user) {
    const now = Date.now();
    for (const [k, s] of Object.entries(this.data.sessions)) if (s.until < now) delete this.data.sessions[k];
    const token = randomBytes(32).toString('hex');
    this.data.sessions[sha(token)] = { user: user.id, until: now + SESSION_MS };
    this.save();
    return { token, user };
  }

  userBySession(token) {
    const s = token && this.data.sessions[sha(token)];
    return s && s.until > Date.now() ? this.data.users.find((u) => u.id === s.user) : undefined;
  }

  logout(token) {
    if (token && delete this.data.sessions[sha(token)]) this.save();
  }

  quizzesOf(user) {
    return this.data.quizzes.filter((q) => q.owner === user.id).sort((a, b) => b.updatedAt - a.updatedAt);
  }

  quiz(user, id) {
    return this.data.quizzes.find((q) => q.id === id && q.owner === user.id);
  }

  saveQuiz(user, id, raw) {
    const clean = cleanQuiz(raw);
    let quiz = id && this.quiz(user, id);
    if (id && !quiz) return null;
    if (!quiz) {
      if (this.quizzesOf(user).length >= MAX_QUIZZES) throw new InputError('Masz już 200 quizów. Usuń któryś, żeby dodać nowy.');
      quiz = { id: randomBytes(8).toString('hex'), owner: user.id };
      this.data.quizzes.push(quiz);
    }
    Object.assign(quiz, clean, { updatedAt: Date.now() });
    this.save();
    return quiz;
  }

  deleteQuiz(user, id) {
    const quiz = this.quiz(user, id);
    if (!quiz) return false;
    this.data.quizzes.splice(this.data.quizzes.indexOf(quiz), 1);
    this.save();
    return true;
  }
}
