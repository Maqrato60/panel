// Rozmowa z serwerem w Javie. W wersji podglądowej (bez serwera) dane zostają w przeglądarce.

import { canLead } from "./ui.js";

export const demo = !!document.querySelector('meta[name="tryb"][content="podglad"]');

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

// Gdy sesja wygaśnie albo ważna zmiana wymaga hasła, strona pyta o nie i ponawia to samo żądanie, więc nic nie ginie.
let unlock = async () => false;
export const onLocked = (ask) => { unlock = ask; };

async function call(method, path, body, again = true, background = false) {
  let res;
  try {
    res = await fetch("/api/" + path, {
      method,
      headers: { ...(body !== undefined && { "Content-Type": "application/json" }), ...(background && { "X-Samo": "1" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Brak połączenia z serwerem. Sprawdź, czy program działa, i spróbuj ponownie.", 0);
  }
  const data = await res.json().catch(() => ({}));
  const entering = ["setup", "login", "passkey"].includes(path);
  if (again && !entering && (res.status === 401 || res.status === 428) && await unlock(res.status)) return call(method, path, body, false);
  if (!res.ok) throw new ApiError(data.error || "Serwer zgłosił błąd.", res.status, data.fields);
  return data;
}

const e = encodeURIComponent;
const server = {
  me: () => call("GET", "me"),
  setup: (data) => call("POST", "setup", data),
  login: (data) => call("POST", "login", data),
  logout: () => call("POST", "logout", {}),
  challenge: () => call("GET", "challenge"),
  passkey: (data) => call("POST", "passkey", data),
  security: () => call("GET", "security"),
  change: (what, data = {}) => call("POST", `security/${what}`, data),
  // Samoczynne odświeżanie nie przedłuża sesji osoby, która odeszła od komputera.
  list: (background) => call("GET", "forms", undefined, true, background),
  get: (id) => call("GET", `forms/${e(id)}`),
  create: (form) => call("POST", "forms", form),
  update: (id, form) => call("PUT", `forms/${e(id)}`, form),
  remove: (id) => call("DELETE", `forms/${e(id)}`),
  mine: (id, tickets) => call("POST", `forms/${e(id)}/mine`, { tickets }),
  edit: (id, ticket, answers) => call("POST", `forms/${e(id)}/edit`, { ticket, answers }),
  mark: (id, rid, changes) => call("PUT", `forms/${e(id)}/responses/${e(rid)}`, changes),
  clear: (id) => call("DELETE", `forms/${e(id)}/responses`),
  withdraw: (id, ticket) => call("POST", `forms/${e(id)}/withdraw`, { ticket }),
  respond: (id, answers, ticket, password) => call("POST", `forms/${e(id)}/responses`, { answers, ticket, password }),
  responses: (id) => call("GET", `forms/${e(id)}/responses`),
  removeResponse: (id, rid) => call("DELETE", `forms/${e(id)}/responses/${e(rid)}`),
};

function local() {
  const KEY = "formularze-podglad-1";
  let db;
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(db)); } catch { /* zostaje w pamięci karty */ } };
  // Jednorazowo włącza w przykładowym formularzu nowe funkcje, żeby było je widać.
  const showcase = () => {
    const form = db.forms["among-us"];
    if (form && !db.showcase) Object.assign(form, { limit: 10, crew: "nick", closes: new Date(Date.now() + 3 * 864e5).toISOString() });
    if (form && !(db.showcase >= 2)) Object.assign(form, { reserve: true, event: new Date(new Date().setHours(20, 0, 0, 0) + 4 * 864e5).toISOString(), message: "Kod pokoju: ABCDEF (przykładowy). Wchodzimy 5 minut wcześniej." });
    if (form && db.showcase !== 3) form.place = "Serwer Europa, rozmawiamy na czacie głosowym";
    db.showcase = 3;
  };
  const ready = (async () => {
    try { db = JSON.parse(localStorage.getItem(KEY)); } catch { /* zaczynamy od nowa */ }
    if (db) {
      for (const f of Object.values(db.forms)) for (const q of f.questions) if (q.type === "color") q.unique ??= true;
      showcase();
      return;
    }
    const [form, samples] = await Promise.all(["among-us.json", "przyklady.json"].map((f) => fetch(f).then((r) => r.json())));
    db = { forms: { [form.id]: form }, responses: { [form.id]: samples } };
    showcase();
  })().then(save);
  // To samo robi serwer: warunek bez swojej opcji znika, a odwrócone granice liczby się zamieniają.
  const tidy = (form) => {
    form.questions.forEach((q, k) => {
      if (q.when && !form.questions.slice(0, k).some((p) => p.id === q.when.id && canLead(p) && p.options.includes(q.when.value))) delete q.when;
      if (q.type === "number" && q.min != null && q.max != null && q.min > q.max) [q.min, q.max] = [q.max, q.min];
      if (q.pickMax > 0 && q.pickMin > q.pickMax) q.pickMin = q.pickMax;
    });
    return form;
  };
  const copyOf = (x) => JSON.parse(JSON.stringify(x));
  const id = () => Math.random().toString(36).slice(2, 12).padEnd(10, "0");
  const need = (key) => { if (!db.forms[key]) throw new ApiError("Nie ma takiego formularza.", 404); return db.forms[key]; };
  const taken = (form) => Object.fromEntries(form.questions.filter((q) => canLead(q) && (q.unique || q.cap > 0)).map((q) => {
    const chosen = db.responses[form.id].flatMap((r) => r.answers[q.id] ?? []);
    return [q.id, q.options.filter((o) => chosen.filter((c) => c === o).length >= (q.unique ? 1 : q.cap))];
  }));
  const checkTaken = (gone, answers) => {
    const wrong = Object.entries(gone).map(([q, list]) => [q, [answers[q] ?? []].flat().find((a) => list.includes(a))]).filter(([, a]) => a != null);
    if (wrong.length) throw new ApiError("Popraw zaznaczone pytania.", 400, Object.fromEntries(wrong.map(([q, a]) => [q, `„${a}” jest już zajęte. Wybierz coś innego.`])));
  };
  const state = (f) => !f.accepting ? "closed" : f.opens && Date.now() < Date.parse(f.opens) ? "soon" : f.closes && Date.now() >= Date.parse(f.closes) ? "ended"
    : f.limit > 0 && db.responses[f.id].length >= f.limit ? (f.reserve ? "reserve" : "full") : "open";
  const isReserve = (f, r, k) => f.limit > 0 && k >= f.limit && !!(f.reserve || r.reserve);
  const view = (f) => {
    const all = db.responses[f.id];
    const color = f.questions.find((q) => q.type === "color")?.id;
    const name = f.questions.find((q) => q.id === f.crew && q.type === "short")?.id;
    return {
      ...f, taken: taken(f), locked: !!f.password, state: state(f), now: new Date().toISOString(),
      ...(f.limit > 0 && { left: Math.max(0, f.limit - all.length) }),
      ...(name && { people: all.map((r, k) => ({ name: r.answers[name], color: r.answers[color], reserve: isReserve(f, r, k) })).filter((p) => typeof p.name === "string") }),
    };
  };
  const actions = {
    me: () => ({ owner: true, lan: "", account: true }),
    login: () => ({ owner: true }),
    logout: () => ({}),
    security: () => ({
      name: "leon", totp: true, codes: 9, passkeysPossible: true, separateKey: true, https: true, encrypted: true,
      passkeys: [{ id: "a", agent: "Chrome, Android", added: new Date(Date.now() - 6 * 864e5).toISOString() }],
      sessions: [{ id: "1", agent: "Chrome, Windows", ip: "198.51.100.7", seen: new Date().toISOString(), current: true }, { id: "2", agent: "Chrome, Android", ip: "198.51.100.23", seen: new Date(Date.now() - 5e6).toISOString() }],
      events: [["logowanie", 0], ["zle-haslo", 3e6, 4], ["logowanie-kluczem", 5e6], ["klucz-dodany", 6 * 864e5], ["kody-wlaczone", 6.1 * 864e5], ["konto", 6.2 * 864e5]]
        .map(([type, ago, count]) => ({ type, count, at: new Date(Date.now() - ago).toISOString(), ip: type === "zle-haslo" ? "203.0.113.90" : "198.51.100.7", agent: "Chrome, Windows" })),
    }),
    change: () => { throw new ApiError("To wersja pokazowa. Zabezpieczenia zmienisz w swoim programie.", 400); },
    list: () => Object.values(db.forms).sort((a, b) => (a.updated < b.updated ? 1 : -1)).map((f) => ({ ...f, state: state(f), responses: db.responses[f.id].length })),
    get: (key) => view(need(key)),
    create: (form) => { const key = id(); db.responses[key] = []; return (db.forms[key] = { ...tidy(form), id: key, updated: new Date().toISOString() }); },
    update: (key, form) => { need(key); return (db.forms[key] = { ...tidy(form), id: key, updated: new Date().toISOString() }); },
    remove: (key) => { delete db.forms[key]; delete db.responses[key]; return {}; },
    mine: (key, tickets) => {
      const f = need(key);
      let queue = 0;
      return db.responses[key].map((r, k) => {
        const reserve = isReserve(f, r, k);
        if (reserve) queue++;
        return { ticket: r.ticket, place: k + 1, reserve, ...(reserve ? { queue } : { message: f.message || "" }), answers: r.answers };
      }).filter((m) => m.ticket && tickets.includes(m.ticket));
    },
    withdraw: (key, ticket) => { need(key); db.responses[key] = db.responses[key].filter((r) => r.ticket !== ticket); return {}; },
    edit: (key, ticket, answers) => {
      const f = need(key), mine = db.responses[key].find((r) => r.ticket === ticket);
      if (!mine) throw new ApiError("Nie ma takiego zgłoszenia.", 404);
      if (["soon", "closed", "ended"].includes(state(f))) throw new ApiError("Zapisy są zamknięte, więc nie można już zmienić odpowiedzi.", 400);
      checkTaken(Object.fromEntries(Object.entries(taken(f)).map(([q, list]) => [q, list.filter((o) => ![mine.answers[q]].flat().includes(o))])), answers);
      Object.assign(mine, { answers, edited: new Date().toISOString() });
      return {};
    },
    mark: (key, rid, changes) => { need(key); Object.assign(db.responses[key].find((r) => r.id === rid) || {}, changes); return {}; },
    clear: (key) => { need(key); db.responses[key] = []; return {}; },
    respond: (key, answers, ticket, password) => {
      if (!["open", "reserve"].includes(state(need(key)))) throw new ApiError("Ten formularz nie przyjmuje już odpowiedzi.", 400);
      const secret = need(key).password;
      if (secret && secret !== password?.trim()) throw new ApiError("Popraw zaznaczone pytania.", 400, { _haslo: "To hasło nie pasuje. Zapytaj o nie organizatora." });
      checkTaken(taken(need(key)), answers);
      db.responses[key].push({ id: id(), ticket, ...(state(need(key)) === "reserve" && { reserve: true }), sent: new Date().toISOString(), answers }); return {}; },
    responses: (key) => { need(key); return db.responses[key]; },
    removeResponse: (key, rid) => { db.responses[key] = db.responses[key].filter((r) => r.id !== rid); return {}; },
  };
  // Baza może być otwarta w kilku kartach, więc każda akcja czyta ją od nowa, a zapisują tylko te, które coś zmieniają.
  const changes = ["create", "update", "remove", "withdraw", "respond", "edit", "mark", "clear", "removeResponse"];
  return Object.fromEntries(Object.entries(actions).map(([name, run]) => [name, async (...args) => {
    await ready;
    try { db = JSON.parse(localStorage.getItem(KEY)) || db; } catch { /* zostaje kopia z pamięci karty */ }
    const result = copyOf(run(...args.map((a) => (a === undefined ? a : copyOf(a)))));
    if (changes.includes(name)) save();
    return result;
  }]));
}

const source = demo ? local() : server;
export const api = {
  ...source,
  // Pola wyliczane przez serwer nie wracają do niego przy zapisie (lista zapisanych bywa duża).
  update: (id, { taken, state, now, left, people, locked, ...form }) => source.update(id, form),
  create: ({ taken, state, now, left, people, locked, ...form }) => source.create(form),
};
