import { api, demo } from "./api.js";
import { astronaut, deadline, h, paint, placesLeft, show, stars, themeClass, timeLeft, toast } from "./ui.js";

const draftKey = (id) => "szkic-" + id;
function readDraft(id) {
  try { return JSON.parse(localStorage.getItem(draftKey(id))) || {}; } catch { return {}; }
}
function writeDraft(id, answers) {
  try {
    if (answers) localStorage.setItem(draftKey(id), JSON.stringify(answers));
    else localStorage.removeItem(draftKey(id));
  } catch { /* szkic to tylko wygoda */ }
}

const CLOSED = {
  closed: ["Ten formularz jest zamknięty", "Nie przyjmuje już odpowiedzi. Jeśli to pomyłka, napisz do osoby, która wysłała Ci link."],
  ended: ["Zapisy już się skończyły", "Termin minął. Jeśli chcesz jeszcze dołączyć, napisz do osoby, która wysłała Ci link."],
  full: ["Wszystkie miejsca są zajęte", "Jeśli ktoś zrezygnuje, miejsce się zwolni. Zajrzyj tu później albo napisz do osoby, która wysłała Ci link."],
};

const isEmpty = (a) => a == null || a === "" || (Array.isArray(a) && !a.length);

export function fillPage(root, form, { preview = false, back, kept, errors } = {}) {
  document.title = form.title || "Formularz bez tytułu";
  const ship = form.theme === "statek";
  const banner = (preview || demo) && h("p", { class: "preview-bar" },
    h("span", {}, preview ? "Podgląd. Odpowiedzi stąd nie zostaną zapisane." : "Wersja pokazowa. Odpowiedzi zostają w tej przeglądarce."),
    back && h("a", { href: back }, "Wróć do edycji"));

  if (form.state !== "open" && !preview) {
    const [heading, text] = CLOSED[form.state] || CLOSED.closed;
    show(root, banner, h("div", { class: "fill " + themeClass(form.theme) },
      scene(form, ship), h("main", { class: "sheet" }, h("div", { class: "closed" },
        h("h2", {}, heading), h("p", {}, text)))));
    return;
  }

  const answers = kept || (preview ? {} : readDraft(form.id));
  const ticket = Array.from({ length: 3 }, () => Math.random().toString(36).slice(2, 10)).join("-");
  const gone = (q) => form.taken?.[q.id] || [];
  const noneLeft = (q) => gone(q).length > 0 && !q.other && q.options.every((o) => gone(q).includes(o));
  for (const q of form.questions) if (!stillFits(q, answers[q.id]) || gone(q).includes(answers[q.id])) delete answers[q.id];
  const cards = new Map();
  const colorQuestion = form.questions.find((q) => q.type === "color");
  const nameQuestion = form.questions.find((q) => q.id === form.crew && q.type === "short") || form.questions.find((q) => q.type === "short");
  const side = scene(form, ship);
  const hero = side.querySelector(".hero");
  const tag = side.querySelector(".nametag");

  const bar = h("div", { class: "tasks", role: "progressbar", "aria-label": "Wypełnione pytania", "aria-valuemin": 0, "aria-valuemax": form.questions.length },
    h("div", { class: "track" }, h("div", { class: "done" })), h("span", {}));

  function refresh() {
    const done = form.questions.filter((q) => !isEmpty(answers[q.id])).length;
    bar.setAttribute("aria-valuenow", done);
    bar.querySelector(".done").style.width = (100 * done) / (form.questions.length || 1) + "%";
    bar.lastChild.textContent = `Wypełnione: ${done} z ${form.questions.length}`;
    if (hero) {
      const color = colorQuestion && answers[colorQuestion.id];
      paint(hero, color || "Czerwony");
      tag.textContent = (nameQuestion && answers[nameQuestion.id]) || "Ty";
    }
  }

  function set(q, value) {
    if (isEmpty(value)) delete answers[q.id];
    else answers[q.id] = value;
    fail(q.id, "");
    if (!preview) writeDraft(form.id, answers);
    if (hero && q === colorQuestion) {
      hero.classList.remove("hop");
      void hero.getBoundingClientRect();
      hero.classList.add("hop");
    }
    refresh();
  }

  function fail(id, message) {
    const card = cards.get(id);
    if (!card) return;
    card.classList.toggle("wrong", !!message);
    card.querySelector(".error").textContent = message;
  }

  function showErrors(errors) {
    const ids = form.questions.map((q) => q.id).filter((id) => errors[id]);
    ids.forEach((id) => fail(id, errors[id]));
    const first = cards.get(ids[0]);
    if (!first) return;
    first.scrollIntoView({ block: "center" });
    first.querySelector("input, textarea, select")?.focus({ preventScroll: true });
  }

  const send = h("button", { class: "send", type: "submit" }, "Wyślij zgłoszenie");
  const sheet = h("form", {
    class: "sheet", novalidate: true,
    async onsubmit(ev) {
      ev.preventDefault();
      if (send.disabled) return;
      const missing = Object.fromEntries(form.questions
        .filter((q) => q.required && isEmpty(answers[q.id]) && !noneLeft(q)).map((q) => [q.id, "To pytanie jest wymagane."]));
      if (Object.keys(missing).length) return showErrors(missing);
      send.disabled = true;
      send.textContent = "Wysyłam…";
      try {
        if (!preview) {
          await api.respond(form.id, answers, ticket);
          writeDraft(form.id, null);
        }
        sent(root, form, {
          name: nameQuestion && answers[nameQuestion.id], color: colorQuestion && answers[colorQuestion.id],
          again: () => api.get(form.id).then((fresh) => fillPage(root, fresh, { preview, back }), (err) => toast(err.message)),
        });
      } catch (err) {
        if (err.status === 400) {
          const fresh = await api.get(form.id).catch(() => form);
          if (fresh.state !== "open") {
            fillPage(root, fresh);
            scrollTo(0, 0);
            return toast(err.message);
          }
          if (!Object.keys(err.fields).length || JSON.stringify([fresh.questions, fresh.taken]) === JSON.stringify([form.questions, form.taken])) {
            // Pytania są te same, więc błąd dotyczy samych odpowiedzi.
          } else if (JSON.stringify(fresh.questions) === JSON.stringify(form.questions)) {
            fillPage(root, fresh, { kept: answers, errors: err.fields });
            return toast("Ktoś był szybszy. Wybierz coś innego i wyślij jeszcze raz.");
          } else {
            fillPage(root, fresh, { kept: answers });
            scrollTo(0, 0);
            return toast("Organizator właśnie zmienił ten formularz. Sprawdź odpowiedzi i wyślij jeszcze raz.");
          }
        }
        showErrors(err.fields || {});
        toast(err.message);
        send.disabled = false;
        send.textContent = "Wyślij zgłoszenie";
      }
    },
  }, form.questions.length > 0 && bar,
    form.questions.map((q) => {
      const card = question(q, answers[q.id], (v) => set(q, v), gone(q), noneLeft(q), q.type === "short" && q.id === form.crew);
      cards.set(q.id, card);
      return card;
    }),
    form.questions.length
      ? h("div", { class: "finish" }, send)
      : h("div", { class: "closed" }, h("h2", {}, "Tu nie ma jeszcze pytań"), h("p", {}, "Osoba, która tworzy ten formularz, musi je najpierw dodać.")));

  show(root, banner, h("div", { class: "fill " + themeClass(form.theme) }, side, sheet));
  refresh();
  if (errors) showErrors(errors);
}

function stillFits(q, value) {
  if (isEmpty(value)) return true;
  if (q.type === "multi") return Array.isArray(value) && (q.other || value.every((v) => q.options.includes(v)));
  if (q.type === "scale") return Number.isInteger(value) && value >= q.min && value <= q.max;
  if (typeof value !== "string") return false;
  return !q.options || q.other || q.options.includes(value);
}

function scene(form, ship) {
  const title = h("div", { class: "words" }, h("h1", {}, form.title || "Formularz bez tytułu"), form.description && h("p", {}, form.description));
  title.append(...details(form));
  if (!ship) return h("header", { class: "side" }, title);
  const mates = form.people ? form.people.slice(-4).map((p) => p.color) : ["Fioletowy", "Żółty", "Zielony", "Błękitny"];
  const crew = mates.map((c) => astronaut(c));
  return h("header", { class: "side ship" }, h("div", { class: "window" }, stars(), title,
    h("div", { class: "deck", "aria-hidden": "true" }, h("div", { class: "crew" }, crew),
      h("div", { class: "you" }, h("span", { class: "nametag" }, "Ty"), astronaut("Czerwony", "hero")))));
}

const MAX_SHOWN = 30;

function details(form) {
  const out = [];
  if (form.state === "open" && form.left != null) out.push(h("p", { class: "fact" }, `${placesLeft(form.left)} z ${form.limit}`));
  if (form.state === "open" && form.closes) {
    const line = h("p", { class: "fact" });
    const skew = Date.parse(form.now) - Date.now(); // zegar gościa może się spieszyć albo spóźniać
    const tick = () => {
      const ms = Date.parse(form.closes) - Date.now() - skew;
      line.textContent = ms > 0 ? `Koniec zapisów: ${deadline(form.closes)} (jeszcze ${timeLeft(ms)})` : "Termin zapisów właśnie minął.";
      return ms > 0;
    };
    if (tick()) {
      const timer = setInterval(() => { if (!line.isConnected || !tick()) clearInterval(timer); }, 15000);
    }
    out.push(line);
  }
  if (form.people) {
    const { people } = form;
    out.push(h("section", { class: "roster" }, h("h2", {}, people.length ? `Zapisani: ${people.length}` : "Nikt się jeszcze nie zapisał"),
      people.length > 0 && h("ul", {}, people.slice(0, MAX_SHOWN).map((p) => h("li", {}, p.color && astronaut(p.color), h("span", {}, p.name)))),
      people.length > MAX_SHOWN && h("p", {}, `i jeszcze ${people.length - MAX_SHOWN}`)));
  }
  return out;
}

function question(q, value, set, gone, noneLeft, visible) {
  const id = "q-" + q.id;
  const group = ["single", "multi", "color", "scale"].includes(q.type);
  const heading = [q.title || "Pytanie bez treści", q.required && h("span", { class: "required" }, "wymagane")];
  const described = [q.help && id + "-help", id + "-error"].filter(Boolean).join(" ");
  const control = CONTROLS[q.type](q, id, value, set, described, gone);
  return h(group ? "fieldset" : "div", { class: "question", "aria-describedby": group && described },
    group ? h("legend", {}, heading) : h("label", { class: "legend", for: id }, heading),
    q.help && h("p", { class: "help", id: id + "-help" }, q.help),
    visible && h("p", { class: "help" }, "Tę odpowiedź zobaczą na liście zapisanych także inne osoby z linkiem."),
    noneLeft && h("p", { class: "note" }, "Wszystko jest już zajęte. Możesz pominąć to pytanie."),
    control,
    h("p", { class: "error", id: id + "-error", role: "alert" }));
}

const field = (type, max) => (q, id, value, set, described) =>
  h("input", { id, type, maxlength: max, value: value || "", autocomplete: "off", "aria-describedby": described, oninput: (e) => set(e.target.value.trim()) });

const CONTROLS = {
  short: field("text", 500),
  date: field("date"),
  time: field("time"),
  long: (q, id, value, set, described) =>
    h("textarea", { id, rows: 4, maxlength: 5000, value: value || "", "aria-describedby": described, oninput: (e) => set(e.target.value.trim()) }),
  select: (q, id, value, set, described, gone) => h("select", { id, "aria-describedby": described, onchange: (e) => set(e.target.value) },
    h("option", { value: "" }, "Wybierz"), q.options.map((o) => h("option", { value: o, selected: o === value, disabled: gone.includes(o) }, gone.includes(o) ? o + " (zajęte)" : o))),
  single: choices, multi: choices,
  color: (q, id, value, set, described, gone) => h("div", { class: "suits" }, q.options.map((o, k) => h("label", {},
    h("input", { type: "radio", name: id, id: `${id}-${k}`, checked: o === value, disabled: gone.includes(o), onchange: () => set(o) }),
    astronaut(o), h("span", {}, o), gone.includes(o) && h("span", { class: "gone" }, "zajęty")))),
  scale(q, id, value, set) {
    const steps = Array.from({ length: q.max - q.min + 1 }, (_, k) => q.min + k);
    return h("div", { class: "scale" },
      h("div", { class: "steps" }, steps.map((n) => h("label", {},
        h("input", { type: "radio", name: id, id: `${id}-${n}`, checked: n === value, onchange: () => set(n) }), h("span", {}, n)))),
      (q.minLabel || q.maxLabel) && h("div", { class: "ends" }, h("span", {}, q.minLabel), h("span", {}, q.maxLabel)));
  },
};

function choices(q, id, value, set, described, gone) {
  const many = q.type === "multi";
  const picked = many ? value || [] : isEmpty(value) ? [] : [value];
  const own = picked.find((p) => !q.options.includes(p));
  const box = h("div", { class: "choices" });
  const text = q.other && h("input", {
    type: "text", id: id + "-own", maxlength: 200, value: own || "", "aria-label": "Własna odpowiedź",
    oninput: () => { box.querySelector("[data-own]").checked = true; read(); },
  });
  function read() {
    const values = [...box.querySelectorAll("input:checked")].map((i) => (i.dataset.own ? text.value.trim() : i.value)).filter(Boolean);
    set(many ? [...new Set(values)] : values[0]);
  }
  const input = (props) => h("input", { type: many ? "checkbox" : "radio", name: id, onchange: read, ...props });
  show(box, q.options.map((o, k) => h("label", {}, input({ id: `${id}-${k}`, value: o, checked: picked.includes(o), disabled: gone.includes(o) }), h("span", {}, o), gone.includes(o) && h("span", { class: "gone" }, "zajęte"))),
    q.other && h("div", { class: "own" }, h("label", {}, input({ id: id + "-x", "data-own": "1", checked: !!own }), h("span", {}, "Inna")), text));
  return box;
}

function sent(root, form, { name, color, again }) {
  const message = form.confirmation || "Odpowiedź zapisana.";
  const title = h("h1", { tabindex: "-1" }, "Zgłoszenie wysłane");
  const more = h("button", { class: "again", onclick: again }, "Wyślij kolejne zgłoszenie");
  if (form.theme === "statek") {
    const line = `${name || "Ta osoba"} nie jest impostorem.`;
    show(root, h("main", { class: "sent space" }, stars(140),
      h("div", { class: "drift" }, astronaut(color || "Czerwony")),
      h("div", { class: "words" }, h("p", { class: "verdict" }, line), title, h("p", {}, message), more)));
  } else {
    show(root, h("main", { class: "sent " + themeClass(form.theme) }, h("div", { class: "words" }, title, h("p", {}, message), more)));
  }
  scrollTo(0, 0);
  title.focus({ preventScroll: true });
}
