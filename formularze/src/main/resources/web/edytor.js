import { api, demo } from "./api.js";
import { asks, canLead, COLORS, astronaut, deadline, confirmDialog, copy, dialog, h, icon, qrPicture, saveFile, show, THEMES, themeClass, toast, when } from "./ui.js";
import { thumbnail } from "./sceny.js";
import { engine } from "./silnik.js";
import { resultsPanel } from "./wyniki.js";

const TYPES = {
  short: "Krótka odpowiedź", long: "Dłuższy tekst", single: "Jedna odpowiedź", multi: "Kilka odpowiedzi",
  select: "Lista rozwijana", color: "Kolor postaci", rank: "Układanie w kolejności",
  scale: "Skala", stars: "Ocena gwiazdkami", number: "Liczba", email: "Adres e-mail", date: "Data", time: "Godzina",
  info: "Tekst bez odpowiedzi", page: "Nowa strona",
};
// Które grupy w Opcjach są rozwinięte. Pamiętamy to do odświeżenia strony.
const openGroups = new Set(["zapisy"]);
const newId = () => "p" + Math.random().toString(36).slice(2, 10);

export const emptyForm = () => ({
  title: "", description: "", theme: "slonce", accepting: true, limit: 0, closes: "", crew: "", reserve: false, event: "", message: "", confirmation: "Dzięki, Twoja odpowiedź została zapisana.",
  questions: [{ id: newId(), type: "single", title: "", help: "", required: false, options: ["Odpowiedź 1"], other: false }],
});

function toLocal(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return new Date(d - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function convert(q, type) {
  const out = { id: q.id, type, title: q.title, help: q.help, required: q.required && asks({ type }), ...(q.when && { when: q.when }) };
  if (type === "color") Object.assign(out, { options: Object.keys(COLORS).slice(0, 12), unique: true });
  else if (["single", "multi", "select", "rank"].includes(type)) {
    out.options = q.options?.length && q.type !== "color" ? q.options : type === "rank" ? ["Odpowiedź 1", "Odpowiedź 2"] : ["Odpowiedź 1"];
    out.other = !!q.other && (type === "single" || type === "multi");
  }
  if (type === "number") Object.assign(out, { min: null, max: null });
  if (type === "stars") Object.assign(out, { min: 1, max: 5 });
  if (type === "scale") Object.assign(out, { min: 1, max: 5, minLabel: "", maxLabel: "" });
  return out;
}

export function editorPage(root, form, tab, me) {
  let active = form.questions[0]?.id;
  let timer, inflight = null, dirty = false;
  const remembered = new Map();
  const status = h("span", { class: "status", role: "status" }, "Zapisano");
  const name = h("span", { class: "name" });
  const body = h("main", { class: "editor" });

  function changed() {
    dirty = true;
    status.textContent = "Zapisuję…";
    name.textContent = form.title || "Formularz bez tytułu";
    clearTimeout(timer);
    timer = setTimeout(save, 500);
  }

  // Zwraca true dopiero wtedy, gdy na serwerze jest najnowsza wersja.
  function save() {
    clearTimeout(timer);
    inflight ??= push().finally(() => { inflight = null; });
    return inflight;
  }

  async function push() {
    while (dirty) {
      dirty = false;
      try {
        await api.update(form.id, form);
      } catch (err) {
        if (err.status === 404) { toast("Ten formularz został usunięty."); return true; }
        dirty = true;
        status.textContent = "Nie zapisano";
        toast(err.message, "Spróbuj ponownie", save);
        return false;
      }
    }
    status.textContent = "Zapisano";
    return true;
  }

  // Zmiana rodzaju pytania nie kasuje opcji: wracają po powrocie do poprzedniego rodzaju.
  function changeType(q, type) {
    const past = remembered.get(q.id) || {};
    if (q.options) past[q.type === "color" ? "color" : "list"] = { options: q.options, other: q.other, unique: q.unique, cap: q.cap, shuffle: q.shuffle };
    if (q.type === "scale") past.scale = { min: q.min, max: q.max, minLabel: q.minLabel, maxLabel: q.maxLabel };
    past[q.type + "+"] = Object.fromEntries(["pickMin", "pickMax", "maxLength", ...(q.type === "stars" || q.type === "number" ? ["min", "max"] : [])].filter((key) => key in q).map((key) => [key, q[key]]));
    remembered.set(q.id, past);
    const next = Object.assign(convert(q, type), past[type + "+"]);
    const old = past[type === "color" || type === "scale" ? type : next.options ? "list" : ""];
    if (old) Object.assign(next, structuredClone(old));
    if (["select", "color", "rank"].includes(type)) next.other = false;
    if (type === "multi" && next.unique) Object.assign(next, { unique: false, cap: 1 });
    return next;
  }

  const warn = (e) => { if (dirty || inflight) { save(); e.preventDefault(); } };
  addEventListener("beforeunload", warn);

  const tabs = { edycja: "Pytania", wyniki: "Odpowiedzi", opcje: "Opcje" };
  const nav = h("nav", { "aria-label": "Części formularza" }, Object.entries(tabs).map(([key, label]) =>
    h("a", { href: `#${key}-${form.id}`, "aria-current": key === tab && "page" }, label)));

  name.textContent = form.title || "Formularz bez tytułu";
  document.title = `${form.title || "Formularz bez tytułu"} – Formularze`;
  show(root, h("header", { class: "bar" },
    h("a", { class: "square", href: "#start", "aria-label": "Wszystkie formularze" }, icon("back")), name, status, nav,
    h("div", { class: "actions" }, h("a", { class: "button quiet", href: "#podglad-" + form.id }, icon("eye"), h("span", {}, "Podgląd")),
      h("button", { onclick: () => shareDialog(form, me) }, icon("share"), h("span", {}, "Udostępnij")))), body);

  if (tab === "wyniki") resultsPanel(body, form);
  else if (tab === "opcje") settings();
  else questions();

  return { hash: `#${tab}-${form.id}`, save, close: () => removeEventListener("beforeunload", warn) };

  function questions(focus) {
    show(body, h("section", { class: "head " + themeClass(form.theme) },
      h("textarea", { class: "title", rows: 1, id: "form-title", "aria-label": "Tytuł formularza", placeholder: "Tytuł formularza", maxlength: 200, value: form.title, oninput: (e) => { form.title = e.target.value.replace(/\s*\n\s*/g, " "); if (form.title !== e.target.value) e.target.value = form.title; changed(); } }),
      h("textarea", { id: "form-description", "aria-label": "Opis formularza", placeholder: "Opis: po co jest ten formularz i co stanie się z odpowiedziami", rows: 2, maxlength: 4000, value: form.description, oninput: (e) => { form.description = e.target.value; changed(); } })),
    h("ol", { class: "questions" }, form.questions.map((q, k) => h("li", {}, q.id === active ? card(q, k) : closed(q)))),
    h("button", { class: "add", onclick: () => insert(form.questions.length, convert({ id: newId(), title: "", help: "", required: false }, "single")) }, icon("plus"), "Dodaj pytanie"));
    if (focus) body.querySelector(focus)?.focus();
  }

  function insert(at, q) {
    if (form.questions.length >= 100) return toast("Formularz może mieć najwyżej 100 pytań.");
    form.questions.splice(at, 0, q);
    active = q.id;
    changed();
    questions("#title-" + q.id);
    body.querySelector(".card")?.scrollIntoView({ block: "nearest" });
  }

  function closed(q) {
    return h("button", { class: "closed-card", id: "open-" + q.id, onclick: () => { active = q.id; questions("#title-" + q.id); } },
      h("strong", {}, q.title || "Pytanie bez treści"),
      h("span", {}, TYPES[q.type] + (q.required ? ", wymagane" : "") + (validWhen(q, form.questions.indexOf(q)) ? `, tylko gdy wybrano „${q.when.value}”` : "")),
      q.options && h("span", { class: "peek" }, q.options.join(", ") + (q.other ? ", Inna" : "")));
  }

  function validWhen(q, k) {
    return !!q.when && form.questions.slice(0, k).some((p) => p.id === q.when.id && canLead(p) && p.options.includes(q.when.value));
  }

  function condition(q, k) {
    const sources = form.questions.slice(0, k).filter((p) => canLead(p) && p.options.some(Boolean));
    if (!sources.length) return null;
    const choices = sources.flatMap((p) => p.options.filter(Boolean).map((value) => ({ id: p.id, value })));
    const current = validWhen(q, k) ? choices.findIndex((c) => c.id === q.when.id && c.value === q.when.value) : -1;
    return h("label", {}, q.type === "page" ? "Kiedy pokazać tę stronę" : "Kiedy pokazać", h("select", { id: "when-" + q.id, onchange: (e) => {
      if (e.target.value === "") delete q.when;
      else q.when = choices[+e.target.value];
      changed();
    } }, h("option", { value: "" }, "Zawsze"), sources.map((p) => h("optgroup", { label: `Gdy w „${p.title || "Pytanie bez treści"}” wybrano` },
      choices.map((c, i) => c.id === p.id && h("option", { value: i, selected: i === current }, c.value))))));
  }

  // Rzadziej używane ustawienia są zwinięte, żeby zwykłe pytanie zostało proste.
  function extras(q, k) {
    const count = (key, label, max) => h("label", {}, label, h("input", { type: "number", min: 1, max, step: 1, inputmode: "numeric", placeholder: "Bez ograniczenia", value: q[key] || "",
      oninput: (e) => { q[key] = Math.max(0, Math.min(max, Math.floor(e.target.valueAsNumber) || 0)); changed(); } }));
    const toggle = (key, label) => h("label", { class: "check" }, h("input", { type: "checkbox", checked: q[key], onchange: (e) => { q[key] = e.target.checked; changed(); } }), label);
    const parts = [
      condition(q, k),
      q.type === "multi" && h("div", { class: "pair" }, count("pickMin", "Najmniej zaznaczeń", 30), count("pickMax", "Najwięcej zaznaczeń", 30)),
      ["single", "select", "multi"].includes(q.type) && h("label", {}, "Ile osób może wybrać tę samą odpowiedź", h("input", {
        type: "number", min: 1, max: 10000, step: 1, inputmode: "numeric", placeholder: "Bez ograniczenia", value: q.unique ? 1 : q.cap || "",
        oninput: (e) => { q.unique = false; q.cap = Math.max(0, Math.min(10000, Math.floor(e.target.valueAsNumber) || 0)); changed(); } })),
      ["short", "long"].includes(q.type) && count("maxLength", "Najwięcej znaków", q.type === "long" ? 5000 : 500),
      q.options && q.type !== "color" && toggle("shuffle", "Każdej osobie pokazuj odpowiedzi w innej kolejności"),
    ].filter(Boolean);
    if (!parts.length) return null;
    const used = validWhen(q, k) || q.pickMin || q.pickMax || q.unique && q.type !== "color" || q.cap || q.maxLength || q.shuffle;
    return h("details", { class: "extras", open: !!used }, h("summary", {}, "Więcej ustawień"), h("div", {}, parts));
  }

  function card(q, k) {
    const bind = (key) => ({ value: q[key] || "", oninput: (e) => { q[key] = e.target.value; changed(); } });
    const move = (to, button) => {
      form.questions.splice(k, 1);
      form.questions.splice(to, 0, q);
      changed();
      questions();
      const target = body.querySelector(button);
      (target?.disabled ? body.querySelector("#title-" + q.id) : target)?.focus();
    };
    return h("section", { class: "card" },
      h("div", { class: "split" },
        h("label", {}, asks(q) ? "Pytanie" : "Nagłówek", h("input", { id: "title-" + q.id, maxlength: 500, ...bind("title") })),
        h("label", {}, "Rodzaj", h("select", { id: "type-" + q.id, onchange: (e) => { form.questions[k] = changeType(q, e.target.value); changed(); questions("#type-" + q.id); } },
          Object.entries(TYPES).map(([key, label]) => h("option", { value: key, selected: key === q.type }, label))))),
      !asks(q) ? h("label", {}, "Tekst", h("textarea", { id: "help-" + q.id, rows: 3, maxlength: 1000, ...bind("help") }))
        : h("label", {}, "Podpowiedź (niewymagana)", h("input", { id: "help-" + q.id, maxlength: 1000, ...bind("help") })),
      q.type === "number" && h("div", { class: "pair" }, [["min", "Najmniejsza liczba"], ["max", "Największa liczba"]].map(([key, label]) =>
        h("label", {}, label, h("input", { type: "number", step: "any", placeholder: "Bez ograniczenia", value: q[key] ?? "", oninput: (e) => { q[key] = Number.isFinite(e.target.valueAsNumber) ? e.target.valueAsNumber : null; changed(); }, onchange: (e) => {
          if (q.min == null || q.max == null || q.min <= q.max) return;
          [q.min, q.max] = [q.max, q.min];
          e.target.closest(".pair").querySelectorAll("input").forEach((input, i) => { input.value = i ? q.max : q.min; });
          changed();
          toast("Najmniejsza liczba była większa od największej. Zamieniono je miejscami.");
        } })))),
      q.type === "color" ? suits(q) : q.options ? options(q) : null,
      q.type === "stars" && h("label", { class: "narrow" }, "Ile gwiazdek", h("select", { onchange: (e) => { q.max = +e.target.value; changed(); } }, [3, 4, 5, 6, 7, 8, 9, 10].map((n) => h("option", { value: n, selected: n === q.max }, n)))),
      q.type === "scale" && h("div", { class: "scale-setup" },
        h("label", {}, "Od", h("select", { onchange: (e) => { q.min = +e.target.value; changed(); } }, [0, 1].map((n) => h("option", { value: n, selected: n === q.min }, n)))),
        h("label", {}, "Do", h("select", { onchange: (e) => { q.max = +e.target.value; changed(); } }, [2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => h("option", { value: n, selected: n === q.max }, n)))),
        h("label", {}, "Opis początku", h("input", { maxlength: 60, ...bind("minLabel") })),
        h("label", {}, "Opis końca", h("input", { maxlength: 60, ...bind("maxLabel") }))),
      extras(q, k),
      h("footer", {},
        !asks(q) ? h("span", {}) : h("label", { class: "check" }, h("input", { type: "checkbox", checked: q.required, onchange: (e) => { q.required = e.target.checked; changed(); } }), "Wymagane"),
        h("div", { class: "tools" },
          h("button", { class: "square up", "aria-label": "Przesuń wyżej", disabled: k === 0, onclick: () => move(k - 1, ".up") }, icon("up")),
          h("button", { class: "square down", "aria-label": "Przesuń niżej", disabled: k === form.questions.length - 1, onclick: () => move(k + 1, ".down") }, icon("down")),
          h("button", { class: "square", "aria-label": "Powiel pytanie", onclick: () => insert(k + 1, { ...structuredClone(q), id: newId() }) }, icon("copy")),
          h("button", { class: "square", "aria-label": "Usuń pytanie", onclick: () => {
            form.questions.splice(k, 1);
            active = form.questions[Math.min(k, form.questions.length - 1)]?.id;
            changed();
            questions();
            toast("Pytanie usunięte", "Cofnij", () => { if (body.isConnected && tab === "edycja") insert(Math.min(k, form.questions.length), q); });
          } }, icon("trash")))));
  }

  function options(q) {
    const box = h("div", { class: "options" });
    let dependent = [];
    const draw = (focus) => {
      show(box, h("span", { class: "caption" }, "Odpowiedzi do wyboru"), q.options.map((o, k) => h("div", { class: "option" },
        h("input", {
          value: o, maxlength: 200, "aria-label": `Odpowiedź ${k + 1}`, 
          // Zależne pytania ustalamy przed pisaniem: w trakcie nazwa może na chwilę zrównać się z inną opcją.
          onfocus: () => { dependent = q.options.indexOf(q.options[k]) === k ? form.questions.filter((p) => p.when?.id === q.id && p.when.value === q.options[k]) : []; },
          oninput: (e) => {
            for (const p of dependent) p.when = { id: q.id, value: e.target.value };
            q.options[k] = e.target.value;
            changed();
          },
          onpaste: (e) => {
            // Wklejona lista: każdy wiersz staje się osobną odpowiedzią.
            const lines = [...new Set(e.clipboardData.getData("text").split(/\r?\n/).map((l) => l.trim().slice(0, 200)).filter(Boolean))];
            if (lines.length < 2) return;
            e.preventDefault();
            const fresh = lines.filter((l) => !q.options.some((o, at) => o === l && at !== k));
            if (!fresh.length) return toast("Wszystkie te odpowiedzi są już na liście.");
            const fits = fresh.slice(0, 30 - q.options.length + 1);
            for (const p of dependent) p.when = { id: q.id, value: fits[0] };
            q.options.splice(k, 1, ...fits);
            changed();
            draw(k + fits.length - 1);
            if (fits.length < fresh.length) toast("Pytanie może mieć najwyżej 30 odpowiedzi, więc część wierszy pominięto.");
          },
          onkeydown: (e) => { if (e.key === "Enter") { e.preventDefault(); addOption(k + 1); } },
        }),
        h("button", { class: "square", "aria-label": `Usuń odpowiedź ${k + 1}`, disabled: q.options.length < 2, onclick: () => { q.options.splice(k, 1); changed(); draw(Math.max(0, k - 1)); } }, icon("close")))),
      h("button", { class: "quiet small", disabled: q.options.length >= 30, onclick: () => addOption(q.options.length) }, "Dodaj odpowiedź"),
      ["single", "multi"].includes(q.type) && h("label", { class: "check" }, h("input", { type: "checkbox", checked: q.other, onchange: (e) => { q.other = e.target.checked; changed(); } }), "Pozwól wpisać własną odpowiedź"));
      if (focus != null) box.querySelectorAll(".option input")[focus]?.select();
    };
    const addOption = (at) => {
      if (q.options.length >= 30) return;
      let n = q.options.length + 1;
      while (q.options.includes("Odpowiedź " + n)) n++;
      q.options.splice(at, 0, "Odpowiedź " + n);
      changed();
      draw(at);
    };
    draw();
    return box;
  }

  function uniqueSwitch(q, label) {
    return h("label", { class: "check" }, h("input", { type: "checkbox", checked: q.unique, onchange: (e) => { q.unique = e.target.checked; changed(); } }), label);
  }

  function suits(q) {
    return [colors(q), uniqueSwitch(q, "Każdy kolor może wybrać tylko jedna osoba")];
  }

  function colors(q) {
    return h("fieldset", { class: "suits pick" }, h("legend", { class: "caption" }, "Kolory do wyboru"), Object.keys(COLORS).map((c) => h("label", {},
      h("input", { type: "checkbox", checked: q.options.includes(c), onchange: (e) => {
        const next = Object.keys(COLORS).filter((o) => (o === c ? e.target.checked : q.options.includes(o)));
        if (!next.length) { e.target.checked = true; return toast("Zostaw co najmniej jeden kolor."); }
        q.options = next;
        changed();
      } }), astronaut(c), h("span", {}, c))));
  }

  function settings() {
    const names = form.questions.filter((q) => q.type === "short");
    const date = (key) => h("input", { type: "datetime-local", value: toLocal(form[key]), onchange: (e) => { form[key] = e.target.value ? new Date(e.target.value).toISOString() : ""; changed(); } });
    const text = (key, max, placeholder) => h("input", { maxlength: max, placeholder, autocomplete: "off", value: form[key] || "", oninput: (e) => { form[key] = e.target.value; changed(); } });
    // Każda grupa jest zwinięta i pokazuje pod nazwą, co jest w niej ustawione.
    const group = (key, title, now, ...content) => {
      const line = h("span", { class: "now" });
      if (now) updates.push(() => { line.textContent = now(); });
      return h("details", { class: "group", open: openGroups.has(key), ontoggle: (e) => { openGroups[e.target.open ? "add" : "delete"](key); } },
        h("summary", {}, h("h2", {}, title), now && line), h("div", { class: "inside" }, content));
    };
    const updates = [];
    const refresh = () => updates.forEach((run) => run());
    const signUps = () => (!form.accepting ? "Zamknięte" : [form.limit > 0 && `limit: ${form.limit}`, form.password && "hasło", form.opens && `od ${when(form.opens)}`, form.closes && `do ${when(form.closes)}`,
      form.reserve && "lista rezerwowa", form.once && "jedno z urządzenia"].filter(Boolean).join(", ") || "Otwarte, bez ograniczeń");
    const meeting = () => [form.event && when(form.event), form.place, form.message && "wiadomość dla zapisanych"].filter(Boolean).join(", ") || "Nic nie ustawiono";
    const box = h("div", { class: "settings", oninput: refresh, onchange: refresh },
      group("zapisy", "Zapisy", signUps, h("section", {},
        h("label", { class: "check" }, h("input", { type: "checkbox", checked: form.accepting, onchange: (e) => { form.accepting = e.target.checked; changed(); } }), "Formularz przyjmuje odpowiedzi"),
        h("p", { class: "help" }, "Po wyłączeniu osoby z linkiem zobaczą informację, że formularz jest zamknięty."),
        h("div", { class: "pair" },
          h("label", {}, "Limit zgłoszeń", h("input", { type: "number", min: 1, max: 10000, step: 1, inputmode: "numeric", placeholder: "Bez limitu", value: form.limit || "", oninput: (e) => { form.limit = Math.max(0, Math.min(10000, Math.floor(e.target.valueAsNumber) || 0)); changed(); } })),
          h("label", {}, "Hasło do zapisów", text("password", 100, "Bez hasła")),
          h("label", {}, "Początek zapisów", date("opens")),
          h("label", {}, "Koniec zapisów", date("closes"))),
        h("p", { class: "help" }, "Osoby z linkiem zobaczą, ile miejsc zostało i ile czasu mają na zapis. Hasło podaj im osobno. Puste pole oznacza brak ograniczenia."),
        h("label", { class: "check" }, h("input", { type: "checkbox", checked: form.reserve, onchange: (e) => { form.reserve = e.target.checked; changed(); } }), "Po zajęciu wszystkich miejsc zapisuj na listę rezerwową"),
        h("p", { class: "help" }, "Gdy ktoś zrezygnuje, pierwsza osoba z rezerwy sama wskakuje na jego miejsce."),
        h("label", { class: "check" }, h("input", { type: "checkbox", checked: form.once, onchange: (e) => { form.once = e.target.checked; changed(); } }), "Jedno zgłoszenie z jednego urządzenia"),
        h("p", { class: "help" }, "Strona nie zaproponuje kolejnego zgłoszenia w tej samej przeglądarce. Z innej przeglądarki nadal da się wysłać następne."))),
      group("spotkanie", "Spotkanie", meeting, h("section", {},
        h("label", {}, "Termin spotkania", h("input", { type: "datetime-local", class: "short", value: toLocal(form.event), onchange: (e) => { form.event = e.target.value ? new Date(e.target.value).toISOString() : ""; changed(); } })),
        h("label", {}, "Miejsce albo link do spotkania", text("place", 300, "Na przykład Discord albo adres")),
        h("label", {}, "Wiadomość, na przykład kod pokoju", h("textarea", { rows: 3, maxlength: 2000, value: form.message || "", oninput: (e) => { form.message = e.target.value; changed(); } })),
        h("p", { class: "help" }, "Termin i miejsce widzi każdy z linkiem. Wiadomość widzą tylko osoby, które mają miejsce: wystarczy, że otworzą link jeszcze raz na tym samym urządzeniu."))),
      group("wyglad", "Wygląd", () => THEMES[form.theme] || THEMES.slonce, h("fieldset", { class: "themes" }, h("legend", { class: "offscreen" }, "Wygląd"), Object.entries(THEMES).map(([key, label]) => h("label", { class: themeClass(key) },
        h("input", { type: "radio", name: "theme", checked: form.theme === key, onchange: () => { form.theme = key; changed(); } }),
        h("span", { class: "swatch" }, thumbnail(key)), h("span", {}, label))))),
      group("lista", "Lista zapisanych", () => (names.some((q) => q.id === form.crew) ? "Widoczna dla osób z linkiem" : "Ukryta"), h("section", {},
        h("label", {}, "Co pokazać osobom z linkiem", h("select", { onchange: (e) => { form.crew = e.target.value; changed(); } },
          h("option", { value: "" }, "Nie pokazuj listy"),
          names.map((q) => h("option", { value: q.id, selected: q.id === form.crew }, `Odpowiedzi na: ${q.title || "Pytanie bez treści"}`)))),
        h("p", { class: "help" }, names.length
          ? "Wybierz pytanie o nick. Na liście będą też osoby zapisane wcześniej, każda z kolorem postaci, jeśli o niego pytasz. Pozostałych odpowiedzi nikt nie zobaczy."
          : "Najpierw dodaj pytanie „Krótka odpowiedź”, na przykład o nick."))),
      group("wysylanie", "Przycisk i podziękowanie", () => `„${form.button || "Wyślij zgłoszenie"}”`, h("section", {},
        h("label", {}, "Napis na przycisku", text("button", 40, "Wyślij zgłoszenie")),
        h("label", {}, "Wiadomość dla osoby, która wypełniła formularz", h("textarea", { rows: 3, maxlength: 1000, value: form.confirmation, oninput: (e) => { form.confirmation = e.target.value; changed(); } })))),
      group("pliki", "Kopia i usuwanie", null, !demo && h("section", {}, h("p", { class: "help" }, "Plik zawiera pytania i ustawienia, także hasło i wiadomość dla zapisanych, ale nie zebrane odpowiedzi. Wczytasz go przyciskiem „Nowy formularz”."),
        h("button", { class: "quiet", onclick: () => {
          const { id, updated, taken, state, now, left, people, locked, ...content } = form;
          saveFile(JSON.stringify(content, null, 2), "application/json", (form.title || "formularz") + ".json");
        } }, "Zapisz formularz do pliku")),
      h("section", {}, h("p", { class: "help" }, "Usunięcie formularza kasuje też odpowiedzi. Żadnej z tych czynności nie da się cofnąć."),
        h("div", { class: "row" }, h("button", { class: "danger", onclick: () => confirmDialog("Usunąć wszystkie odpowiedzi?", "Formularz zostanie, ale znikną wszystkie zgłoszenia. Tego nie da się cofnąć.", "Usuń odpowiedzi", async () => {
          try { await api.clear(form.id); toast("Odpowiedzi usunięte"); } catch (err) { toast(err.message); }
        }) }, "Usuń wszystkie odpowiedzi"),
        h("button", { class: "danger", onclick: () => confirmDialog("Usunąć ten formularz?", "Znikną też wszystkie zebrane odpowiedzi. Tego nie da się cofnąć.", "Usuń formularz", async () => {
          clearTimeout(timer);
          dirty = false;
          try { await api.remove(form.id); toast("Formularz usunięty"); location.hash = "start"; } catch (err) { toast(err.message); }
        }) }, "Usuń formularz")))));
    refresh();
    show(body, box);
  }
}

// Gotowy tekst na czat: tytuł, najważniejsze szczegóły i link.
const invitation = (form, link) => [form.title || "Zapisy", form.event && `Termin: ${deadline(form.event)}`, form.place && `Miejsce: ${form.place}`,
  form.limit > 0 && `Liczba miejsc: ${form.limit}`, form.closes && `Zapisy do: ${deadline(form.closes)}`, `Zapisz się: ${link}`].filter(Boolean).join("\n");

export function shareDialog(form, me) {
  const isLocal = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
  const link = demo ? "" : `${isLocal ? me.lan : location.origin}/#f-${form.id}`;
  if (demo) {
    return dialog("Udostępnij", h("p", {}, "To wersja pokazowa, więc odpowiedzi innych osób nie trafią do Ciebie. Link do wysłania dostaniesz po uruchomieniu programu na komputerze."));
  }
  const code = h("div", { class: "qr-box" });
  engine().then((cpp) => { const rows = cpp.qr(link); if (rows) code.append(qrPicture(rows)); }).catch(() => { /* link wystarczy */ });
  dialog("Udostępnij", !form.accepting && h("p", { class: "note" }, "Ten formularz jest teraz zamknięty. Włącz przyjmowanie odpowiedzi w Opcjach."),
    form.accepting && form.closes && Date.parse(form.closes) <= Date.now() && h("p", { class: "note" }, "Termin zapisów już minął. Możesz go zmienić w Opcjach."),
    h("label", {}, "Link do wypełnienia", h("input", { readonly: true, value: link, onfocus: (e) => e.target.select() })),
    h("div", { class: "row" }, h("button", { onclick: () => copy(link, "Link skopiowany") }, "Kopiuj link"),
      h("button", { class: "quiet", onclick: () => copy(invitation(form, link), "Zaproszenie skopiowane") }, "Kopiuj zaproszenie")),
    code,
    isLocal && h("p", { class: "help" }, "Link działa u osób w tej samej sieci Wi-Fi, dopóki program jest włączony na tym komputerze."));
}
