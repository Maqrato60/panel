// Wspólne klocki interfejsu. Tekst od ludzi trafia na stronę wyłącznie jako tekst, nigdy jako HTML.

export function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [name, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (name.startsWith("on")) el.addEventListener(name.slice(2), value);
    else if (name === "class") el.className = value;
    else if (name === "value" || name === "checked" || name === "disabled") el[name] = value;
    else if (name === "vars") for (const [k, v] of Object.entries(value)) el.style.setProperty(k, v);
    else el.setAttribute(name, value === true ? "" : value);
  }
  add(el, children);
  return el;
}

function add(el, children) {
  for (const child of children.flat(Infinity)) if (child != null && child !== false) el.append(child);
}

export function show(root, ...children) {
  root.replaceChildren();
  add(root, children);
}

// Tylko dla stałych rysunków zapisanych w tym kodzie.
export function drawing(markup) {
  const box = document.createElement("template");
  box.innerHTML = markup.trim();
  return box.content.firstElementChild;
}

export const COLORS = {
  "Czerwony": "#d12a2a", "Niebieski": "#2747d8", "Zielony": "#1c8a3a", "Różowy": "#f06cc0",
  "Pomarańczowy": "#f28a1c", "Żółty": "#f7e14a", "Czarny": "#454d59", "Biały": "#e6edf5",
  "Fioletowy": "#7440c9", "Brązowy": "#80552b", "Błękitny": "#4fe0dc", "Limonkowy": "#6fe04a",
  "Bordowy": "#6d2140", "Szary": "#8494a3", "Beżowy": "#b9a384", "Koralowy": "#f08080",
};

export function astronaut(color = "Czerwony", className = "") {
  const el = drawing(`
<svg viewBox="0 0 120 152" aria-hidden="true" fill="var(--suit)" stroke="#17202b" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">
  <path d="M61 15V6" fill="none"/><circle cx="61" cy="5.500" r="3" fill="#17202b" stroke="none"/>
  <rect x="13" y="72" width="28" height="45" rx="10"/>
  <path d="M36 108h22v31a7 7 0 0 1-7 7H39a7 7 0 0 1-7-7z"/><path d="M64 108h23l3 31a7 7 0 0 1-7 7H70a7 7 0 0 1-7-7z"/>
  <path d="M33 78h56l4 36a8 8 0 0 1-8 9H38a8 8 0 0 1-8-9z"/>
  <path class="shade" d="M33 104h59l1 10a8 8 0 0 1-8 9H38a8 8 0 0 1-8-9z" stroke="none"/>
  <path d="M33 78h56l4 36a8 8 0 0 1-8 9H38a8 8 0 0 1-8-9z" fill="none"/>
  <path d="M86 86c10 3 15 9 17 18" fill="none" stroke-width="17"/><path d="M86 86c10 3 15 9 17 18" fill="none" stroke="var(--suit)" stroke-width="8"/>
  <circle cx="61" cy="49" r="35"/>
  <path class="shade" d="M29 58a34 34 0 0 0 64 0 34 34 0 0 1-64 0z" stroke="none"/>
  <rect x="45" y="32" width="54" height="33" rx="16" fill="#bfe8f2"/>
  <path d="M58 42h20" fill="none" stroke="#fff" stroke-width="6"/>
</svg>`);
  el.setAttribute("class", "astronaut " + className);
  paint(el, color);
  return el;
}

export function paint(el, color) {
  el.style.setProperty("--suit", COLORS[color] || COLORS["Czerwony"]);
}

const PATHS = {
  back: "M15 5l-7 7 7 7", up: "M6 15l6-6 6 6", down: "M6 9l6 6 6-6", plus: "M12 5v14M5 12h14", close: "M6 6l12 12M18 6L6 18",
  eye: "M2 12c5-8 15-8 20 0-5 8-15 8-20 0zM12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z", share: "M12 15V4M8 8l4-4 4 4M5 12v8h14v-8",
  shield: "M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM8.500 12l2.500 2.500 4.500-5", warn: "M12 4l9 16H3zM12 10v4M12 17v.1", out: "M10 4H5v16h5M14 8l4 4-4 4M18 12H9",
  trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5", copy: "M9 9h11v11H9zM5 15H4V4h11v1",
};
export const icon = (name) => drawing(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"><path d="${PATHS[name]}"/></svg>`);

export function qrPicture(rows, label = "Kod QR z linkiem do formularza") {
  const size = rows.length + 8; // margines 4 pól, wymagany przez skanery
  const path = rows.flatMap((row, y) => row.map((dark, x) => (dark ? `M${x + 4} ${y + 4}h1v1h-1z` : ""))).join("");
  return drawing(`<svg class="qr" viewBox="0 0 ${size} ${size}" role="img" aria-label="${label}" shape-rendering="crispEdges"><path fill="#fff" d="M0 0h${size}v${size}H0z"/><path fill="#000" d="${path}"/></svg>`);
}

export function stars(count = 90) {
  let seed = 7;
  const next = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const dots = Array.from({ length: count }, () =>
    `<circle cx="${(next() * 800).toFixed(1)}" cy="${(next() * 900).toFixed(1)}" r="${(0.7 + next() ** 4 * 1.6).toFixed(1)}" opacity="${(0.35 + next() * 0.65).toFixed(2)}"/>`);
  return drawing(`<svg class="stars" viewBox="0 0 800 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true" fill="#fff">${dots.join("")}</svg>`);
}

export const THEMES = { statek: "Statek kosmiczny", slonce: "Słońce", koral: "Koral", las: "Las", woda: "Woda", sliwka: "Śliwka", malina: "Malina", mieta: "Mięta",
  klocki: "Klocki", tor: "Tor przeszkód", arena: "Arena", plansza: "Planszówki", impreza: "Przyjęcie", kino: "Kino", boisko: "Boisko", biwak: "Biwak", zamek: "Zamek", pizza: "Pizza", czat: "Czat", ksiazki: "Książki" };
export const themeClass = (theme) => "theme-" + (THEMES[theme] ? theme : "slonce");

let toastTimer;
export function toast(message, action, run) {
  const box = document.getElementById("toast");
  const hide = () => box.replaceChildren();
  show(box, h("div", {}, h("span", {}, message), action && h("button", { onclick: () => { hide(); run(); } }, action)));
  clearTimeout(toastTimer);
  toastTimer = setTimeout(hide, action ? 8000 : 4000);
}

export function dialog(title, ...content) {
  const box = h("dialog", { "aria-label": title },
    h("header", {}, h("h2", {}, title), h("button", { class: "square", "aria-label": "Zamknij", onclick: () => box.close() }, icon("close"))),
    content);
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  box.showModal();
  return box;
}

export function saveFile(content, type, name) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  h("a", { href: url, download: name.replace(/[\\/:*?"<>|]/g, "").trim() || "plik" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

export function confirmDialog(title, text, action, run) {
  const box = dialog(title, h("p", {}, text), h("div", { class: "row" },
    h("button", { class: "danger", onclick: () => { box.close(); run(); } }, action),
    h("button", { class: "quiet", onclick: () => box.close() }, "Anuluj")));
}

export async function copy(text, done) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Na adresach http:// schowek bywa zablokowany, więc zostaje starsza metoda.
    const field = h("textarea", { class: "offscreen" });
    field.value = text;
    (document.querySelector("dialog[open]") || document.body).append(field);
    field.select();
    const ok = document.execCommand("copy");
    field.remove();
    if (!ok) return toast("Przeglądarka zablokowała kopiowanie. Zaznacz tekst i skopiuj go ręcznie.");
  }
  toast(done);
}

const FORMS = new Intl.PluralRules("pl");
// Pytanie warunkowe widać tylko wtedy, gdy we wcześniejszym (też widocznym) pytaniu wybrano daną opcję.
export function visibleQuestions(questions, answers) {
  const shown = new Set();
  let page = true; // warunek przy nowej stronie dotyczy wszystkich pytań na niej
  return questions.filter((q) => {
    const answer = q.when && shown.has(q.when.id) ? answers[q.when.id] : null;
    let ok = !q.when || (Array.isArray(answer) ? answer.includes(q.when.value) : answer === q.when.value);
    if (q.type === "page") page = ok;
    ok = ok && page;
    if (ok) shown.add(q.id);
    return ok;
  });
}
// Nagłówki i nowe strony nie mają odpowiedzi.
export const asks = (q) => q.type !== "info" && q.type !== "page";
// Warunek „pokaż, gdy wybrano” może wskazywać tylko pytania, w których coś się wybiera.
export const canLead = (q) => !!q.options && q.type !== "rank";
export const placeLink = (text) => (/^https?:\/\/\S+$/.test(text) ? h("a", { href: text, target: "_blank", rel: "noopener noreferrer" }, text) : text);
export const answersCount = (n) => `${n} ${{ one: "odpowiedź", few: "odpowiedzi" }[FORMS.select(n)] || "odpowiedzi"}`;
export function placesLeft(n) {
  const form = FORMS.select(n);
  return form === "one" ? "Zostało 1 miejsce" : form === "few" ? `Zostały ${n} miejsca` : `Zostało ${n} miejsc`;
}
export function timeLeft(ms) {
  const minutes = Math.max(1, Math.ceil(ms / 60000));
  const d = Math.floor(minutes / 1440), g = Math.floor((minutes % 1440) / 60), m = minutes % 60;
  if (d) return `${d} ${d === 1 ? "dzień" : "dni"}${g ? ` ${g} godz.` : ""}`;
  return g ? `${g} godz.${m ? ` ${m} min` : ""}` : `${m} min`;
}
export const deadline = (iso) => new Date(iso).toLocaleString("pl", { weekday: "long", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
export const STATES = { soon: "przed zapisami", closed: "zamknięty", ended: "po terminie", full: "komplet", reserve: "lista rezerwowa" };
export const when = (iso) => new Date(iso).toLocaleString("pl", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
