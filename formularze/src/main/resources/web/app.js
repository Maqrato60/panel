import { api, demo } from "./api.js";
import { entryPage, securityPage } from "./konto.js";
import { editorPage, emptyForm } from "./edytor.js";
import { thumbnail } from "./sceny.js";
import { TEMPLATES } from "./szablony.js";
import { answersCount, dialog, h, icon, show, STATES, themeClass, toast, when } from "./ui.js";
import { fillPage, openForm } from "./wypelnianie.js";

const root = document.getElementById("app");
let leave = null;
let turn = 0;

async function route() {
  const mine = ++turn;
  const [, view, id] = location.hash.match(/^#(f|edycja|wyniki|opcje|podglad)-([a-z0-9-]+)$/) || [];
  document.querySelectorAll("dialog").forEach((d) => d.close());
  if (leave) {
    const saved = await leave.save();
    if (mine !== turn) return;
    if (!saved) return history.replaceState(null, "", leave.hash); // zostajemy, żeby nie zgubić zmian
    leave.close();
    leave = null;
  }
  try {
    if (view === "f") {
      const form = await api.get(id);
      if (mine === turn) await openForm(root, form, () => mine === turn);
    } else {
      const me = await api.me();
      if (mine !== turn) return;
      if (!me.owner || (demo && location.hash === "#logowanie")) return entryPage(root, me, () => { if (demo) location.hash = "start"; else route(); });
      if (location.hash === "#bezpieczenstwo") await securityPage(root, () => mine === turn);
      else if (!view) await homePage(mine, me);
      else {
        const form = await api.get(id);
        if (mine !== turn) return;
        if (view === "podglad") fillPage(root, form, { preview: true, back: "#edycja-" + id });
        else leave = editorPage(root, form, view, me);
      }
    }
    if (mine === turn) scrollTo(0, 0);
  } catch (err) {
    if (mine !== turn) return;
    show(root, h("main", { class: "empty" }, h("h1", {}, err.status === 404 ? "Nie ma takiego formularza" : "Nie udało się otworzyć strony"),
      h("p", {}, err.status === 404 ? "Mógł zostać usunięty albo link jest niepełny. Poproś o niego jeszcze raz." : err.message),
      h("button", { onclick: route }, "Spróbuj ponownie")));
  }
}

async function logout() {
  if (demo) { location.hash = "logowanie"; return; }
  try { await api.logout(); } catch (err) { return toast(err.message); }
  route();
}

function create() {
  const box = dialog("Nowy formularz", h("div", { class: "templates" }, TEMPLATES.map((t) =>
    h("button", { class: "quiet", onclick: () => { box.close(); add(t.make); } },
      h("span", { class: "swatch " + themeClass(t.theme) }, thumbnail(t.theme)), h("span", { class: "what" }, h("strong", {}, t.name), h("span", {}, t.about))))),
    h("label", {}, "Albo wczytaj z pliku", h("input", { type: "file", accept: ".json,application/json", onchange: async (e) => {
      const file = e.target.files[0];
      box.close();
      if (file) add(() => fromFile(file));
    } })));
  box.classList.add("wide");
}

async function fromFile(file) {
  let form;
  try { form = JSON.parse(await file.text()); } catch { /* zły plik zgłaszamy niżej */ }
  if (!Array.isArray(form?.questions) || !form.questions.every((q) => q && typeof q.id === "string" && q.type)) throw new Error("To nie jest plik zapisany z tej strony.");
  return { ...emptyForm(), ...form };
}

async function add(make) {
  try {
    const form = await api.create(await make());
    location.hash = "edycja-" + form.id;
  } catch (err) { toast(err.message || "Nie udało się utworzyć formularza."); }
}

// Kopia ma te same pytania i ustawienia, ale bez odpowiedzi, dat i wiadomości z poprzedniego razu.
const duplicate = (id) => add(async () => {
  const form = await api.get(id);
  return { ...form, title: `${form.title || "Formularz"} (kopia)`.slice(0, 200), accepting: true, opens: "", closes: "", event: "", message: "" };
});

async function homePage(mine, me) {
  const forms = await api.list();
  if (mine !== turn) return;
  document.title = "Formularze";
  show(root, h("header", { class: "home-head" }, h("div", {}, h("h1", {}, "Formularze"), h("button", { onclick: create }, icon("plus"), "Nowy formularz")),
      h("nav", { "aria-label": "Konto" }, h("a", { href: "#bezpieczenstwo" }, icon("shield"), "Bezpieczeństwo"),
        h("button", { onclick: logout }, icon("out"), "Wyloguj"))),
    demo && h("p", { class: "preview-bar" }, "Wersja pokazowa z przykładowymi odpowiedziami. Twoje zmiany zostają w tej przeglądarce."),
    h("main", { class: "home" }, (me.fails > 0 || me.weak) && h("p", { class: "note alert" }, icon("warn"), h("span", {},
      me.fails > 0 && `Przed Twoim ostatnim logowaniem ktoś ${me.fails === 1 ? "raz podał" : `${me.fails} razy podał`} złe hasło lub kod. `,
      me.weak && "Do panelu wystarcza teraz samo hasło. ", h("a", { href: "#bezpieczenstwo" }, me.weak ? "Włącz kody z aplikacji" : "Zobacz dziennik"))),
      forms.length ? h("ul", {}, forms.map((f) => h("li", {},
      h("a", { href: "#edycja-" + f.id },
        h("span", { class: "swatch " + themeClass(f.theme) }, thumbnail(f.theme)),
        h("span", { class: "what" }, h("strong", {}, f.title || "Formularz bez tytułu"), h("span", {}, "Zmieniony " + when(f.updated) + (STATES[f.state] ? ", " + STATES[f.state] : "")))),
      h("a", { class: "count", href: "#wyniki-" + f.id }, f.limit ? `${f.responses} z ${f.limit} miejsc` : answersCount(f.responses)),
      h("button", { class: "square", title: "Powiel", "aria-label": `Powiel formularz ${f.title}`, onclick: () => duplicate(f.id) }, icon("copy")))))
      : h("div", { class: "empty" }, h("h2", {}, "Nie masz jeszcze formularzy"), h("p", {}, "Kliknij „Nowy formularz” i dodaj pierwsze pytanie.")),
      me.version && h("p", { class: "version" }, `Wersja programu: ${me.version}`)));
}

addEventListener("hashchange", route);
route();
