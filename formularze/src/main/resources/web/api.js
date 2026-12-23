// Rozmowa z serwerem w Javie. W wersji podglądowej (bez serwera) dane zostają w przeglądarce.

export const demo = !!document.querySelector('meta[name="tryb"][content="podglad"]');

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

async function call(method, path, body) {
  let res;
  try {
    res = await fetch("/api/" + path, {
      method,
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Brak połączenia z serwerem. Sprawdź, czy program działa, i spróbuj ponownie.", 0);
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(data.error || "Serwer zgłosił błąd.", res.status, data.fields);
  return data;
}

const e = encodeURIComponent;
const server = {
  me: () => call("GET", "me"),
  login: (key) => call("POST", "login", { key }),
  list: () => call("GET", "forms"),
  get: (id) => call("GET", `forms/${e(id)}`),
  create: (form) => call("POST", "forms", form),
  update: (id, form) => call("PUT", `forms/${e(id)}`, form),
  remove: (id) => call("DELETE", `forms/${e(id)}`),
  respond: (id, answers, ticket) => call("POST", `forms/${e(id)}/responses`, { answers, ticket }),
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
    db.showcase = true;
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
  })();
  const copyOf = (x) => JSON.parse(JSON.stringify(x));
  const id = () => Math.random().toString(36).slice(2, 12).padEnd(10, "0");
  const need = (key) => { if (!db.forms[key]) throw new ApiError("Nie ma takiego formularza.", 404); return db.forms[key]; };
  const taken = (form) => Object.fromEntries(form.questions.filter((q) => q.unique).map((q) => {
    const chosen = db.responses[form.id].map((r) => r.answers[q.id]);
    return [q.id, q.options.filter((o) => chosen.includes(o))];
  }));
  const state = (f) => !f.accepting ? "closed" : f.closes && Date.now() >= Date.parse(f.closes) ? "ended"
    : f.limit > 0 && db.responses[f.id].length >= f.limit ? "full" : "open";
  const view = (f) => {
    const all = db.responses[f.id];
    const color = f.questions.find((q) => q.type === "color")?.id;
    const name = f.questions.find((q) => q.id === f.crew && q.type === "short")?.id;
    return {
      ...f, taken: taken(f), state: state(f), now: new Date().toISOString(),
      ...(f.limit > 0 && { left: Math.max(0, f.limit - all.length) }),
      ...(name && { people: all.filter((r) => typeof r.answers[name] === "string").map((r) => ({ name: r.answers[name].slice(0, 40), color: r.answers[color] })) }),
    };
  };
  const actions = {
    me: () => ({ owner: true, lan: "" }),
    list: () => Object.values(db.forms).sort((a, b) => (a.updated < b.updated ? 1 : -1)).map((f) => ({ ...f, state: state(f), responses: db.responses[f.id].length })),
    get: (key) => view(need(key)),
    create: (form) => { const key = id(); db.responses[key] = []; return (db.forms[key] = { ...form, id: key, updated: new Date().toISOString() }); },
    update: (key, form) => { need(key); return (db.forms[key] = { ...form, id: key, updated: new Date().toISOString() }); },
    remove: (key) => { delete db.forms[key]; delete db.responses[key]; return {}; },
    respond: (key, answers) => {
      if (state(need(key)) !== "open") throw new ApiError("Ten formularz nie przyjmuje już odpowiedzi.", 400);
      const gone = Object.entries(taken(need(key))).filter(([q, list]) => list.includes(answers[q]));
      if (gone.length) throw new ApiError("Popraw zaznaczone pytania.", 400, Object.fromEntries(gone.map(([q]) => [q, `„${answers[q]}” jest już zajęte. Wybierz coś innego.`])));
      db.responses[key].push({ id: id(), sent: new Date().toISOString(), answers }); return {}; },
    responses: (key) => { need(key); return db.responses[key]; },
    removeResponse: (key, rid) => { db.responses[key] = db.responses[key].filter((r) => r.id !== rid); return {}; },
  };
  return Object.fromEntries(Object.entries(actions).map(([name, run]) => [name, async (...args) => {
    await ready;
    const result = copyOf(run(...args.map((a) => (a === undefined ? a : copyOf(a)))));
    save();
    return result;
  }]));
}

const source = demo ? local() : server;
export const api = {
  ...source,
  // Pola wyliczane przez serwer nie wracają do niego przy zapisie (lista zapisanych bywa duża).
  update: (id, { taken, state, now, left, people, ...form }) => source.update(id, form),
};
