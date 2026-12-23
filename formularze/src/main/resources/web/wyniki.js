import { api, demo } from "./api.js";
import { engine } from "./silnik.js";
import { answersCount, astronaut, COLORS, confirmDialog, copy, h, icon, show, toast, when } from "./ui.js";

const number = (n) => n.toLocaleString("pl", { maximumFractionDigits: 1 });
const asText = (a) => (a == null ? "" : Array.isArray(a) ? a.join(", ") : String(a));

export async function resultsPanel(root, form) {
  show(root, h("p", { class: "loading" }, "Wczytuję odpowiedzi…"));
  let responses, cpp;
  try {
    [responses, cpp] = await Promise.all([api.responses(form.id), engine()]);
  } catch (err) {
    show(root, h("div", { class: "empty" }, h("h2", {}, "Nie udało się wczytać odpowiedzi"), h("p", {}, err.message),
      h("button", { onclick: () => resultsPanel(root, form) }, "Spróbuj ponownie")));
    return;
  }
  if (!responses.length) {
    show(root, h("div", { class: "empty" }, h("h2", {}, "Nie ma jeszcze odpowiedzi"),
      h("p", {}, "Kliknij „Udostępnij” i wyślij link. Gdy ktoś wypełni formularz, zobaczysz tu podsumowanie."),
      h("button", { onclick: () => resultsPanel(root, form) }, "Sprawdź teraz")));
    return;
  }
  show(root, h("div", { class: "results" },
    h("div", { class: "results-head" }, h("h1", {}, answersCount(responses.length)),
      h("div", { class: "row" },
        h("button", { class: "quiet", onclick: () => resultsPanel(root, form) }, "Odśwież"),
        demo ? h("button", { class: "quiet", onclick: () => copy(csv(form, responses), "Tabela skopiowana") }, "Kopiuj tabelę")
          : h("button", { class: "quiet", onclick: () => download(form, responses) }, "Pobierz do Excela"))),
    form.questions.map((q) => summary(q, responses.map((r) => r.answers[q.id]).filter((a) => a != null), cpp)),
    draw(form, responses, cpp),
    table(root, form, responses)));
}

function summary(q, answers, cpp) {
  const content = !answers.length ? h("p", { class: "help" }, "Nikt jeszcze nie odpowiedział na to pytanie.")
    : q.options ? choiceSummary(q, answers, cpp)
    : q.type === "scale" ? scaleSummary(q, answers, cpp)
    : h("ul", { class: "texts" }, answers.map((a) => h("li", {}, asText(a))));
  return h("section", { class: "summary" }, h("h2", {}, q.title || "Pytanie bez treści"), content);
}

function bars(rows, total) {
  return h("ul", { class: "bars" }, rows.map(({ label, votes, best, color }) => h("li", { class: best && "best" },
    h("span", { class: "label" }, color && astronaut(color), label),
    h("span", { class: "rail" }, h("span", { vars: { width: (100 * votes) / total + "%" } })),
    h("span", { class: "votes" }, votes))));
}

function grouped(texts) {
  const counts = new Map();
  for (const t of texts) counts.set(t, (counts.get(t) || 0) + 1);
  return [...counts].map(([t, n]) => (n > 1 ? `${t} (${n})` : t)).join(", ");
}

function choiceSummary(q, answers, cpp) {
  const picks = answers.map((a) => (Array.isArray(a) ? a : [a]));
  const known = picks.map((p) => p.map((o) => q.options.indexOf(o)).filter((k) => k >= 0));
  const extra = picks.flat().filter((o) => !q.options.includes(o));
  const { votes, best, pair, covered } = cpp.choices(known, q.options.length);
  const top = votes[best];
  const rows = q.options.map((label, k) => ({ label, votes: votes[k], best: top > 0 && votes[k] === top, color: q.type === "color" && COLORS[label] && label }));
  const helpful = q.type === "multi" && q.options.length > 2 && covered > top;
  return [bars(rows, answers.length),
    helpful && h("p", { class: "insight" }, `Najwięcej osób pokryją razem „${q.options[pair[0]]}” i „${q.options[pair[1]]}”: ${covered} z ${answers.length}.`),
    extra.length > 0 && h("p", { class: "help" }, (q.other ? "Inne odpowiedzi: " : "Odpowiedzi, których nie ma już na liście: ") + grouped(extra))];
}

function scaleSummary(q, answers, cpp) {
  const values = answers.filter((v) => Number.isInteger(v) && v >= 0 && v <= 10);
  if (!values.length) return h("p", { class: "help" }, "Wcześniejsze odpowiedzi nie były liczbami, więc nie ma czego podsumować.");
  const { mean, median, votes } = cpp.scale(values, 10);
  const top = Math.max(...votes);
  const rows = votes.map((v, n) => ({ label: String(n), votes: v, best: v > 0 && v === top, n })).filter((r) => (r.n >= q.min && r.n <= q.max) || r.votes);
  return [h("p", { class: "insight" }, `Średnia ${number(mean)}, mediana ${number(median)}. ${q.minLabel && q.maxLabel ? `${q.min} to „${q.minLabel}”, ${q.max} to „${q.maxLabel}”.` : ""}`), bars(rows, values.length)];
}

// Losuje równe pokoje z osób, które podały nick. Wynik znika po odświeżeniu, więc można go skopiować.
function draw(form, responses, cpp) {
  const nameQuestion = form.questions.find((q) => q.id === form.crew && q.type === "short") || form.questions.find((q) => q.type === "short");
  const colorQuestion = form.questions.find((q) => q.type === "color");
  const people = nameQuestion ? responses.filter((r) => typeof r.answers[nameQuestion.id] === "string") : [];
  if (people.length < 2) return null;
  const ship = form.theme === "statek";
  const word = ship ? "Pokój" : "Grupa";
  const size = h("input", { type: "number", id: "room-size", min: 2, max: 100, inputmode: "numeric", value: ship ? 10 : 4 });
  const result = h("div", { class: "rooms", role: "status" });
  function run() {
    const max = Math.max(2, Math.min(100, Math.floor(size.valueAsNumber) || 2));
    size.value = max;
    const { count, rooms } = cpp.rooms(people.length, max);
    const lists = Array.from({ length: count }, (_, k) => people.filter((_, p) => rooms[p] === k));
    const nick = (r) => asText(r.answers[nameQuestion.id]);
    const smallest = Math.min(...lists.map((l) => l.length));
    show(result, ship && smallest < 4 && h("p", { class: "note" }, "Do partii Among Us potrzeba co najmniej 4 osób w pokoju. Zwiększ liczbę osób w pokoju albo poczekaj na kolejne zgłoszenia."),
      h("div", { class: "room-list" }, lists.map((list, k) => h("section", {}, h("h3", {}, `${word} ${k + 1}`),
        h("ul", {}, list.map((r) => h("li", {}, COLORS[r.answers[colorQuestion?.id]] && astronaut(r.answers[colorQuestion.id]), h("span", {}, nick(r)))))))),
      h("button", { class: "quiet", onclick: () => copy(lists.map((list, k) => `${word} ${k + 1}: ${list.map(nick).join(", ")}`).join("\n"), "Składy skopiowane") }, "Kopiuj składy"));
  }
  return h("section", { class: "summary" }, h("h2", {}, ship ? "Losowanie pokoi" : "Losowanie grup"),
    h("p", { class: "help" }, `Podzieli ${people.length === responses.length ? "wszystkich zapisanych" : "osoby, które podały nick,"} losowo i po równo.`),
    h("div", { class: "row draw" }, h("label", { for: "room-size" }, ship ? "Najwięcej osób w pokoju" : "Najwięcej osób w grupie"), size, h("button", { onclick: run }, "Losuj składy")), result);
}

function table(root, form, responses) {
  return h("section", { class: "summary" }, h("h2", {}, "Wszystkie zgłoszenia"), h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Tabela zgłoszeń" }, h("table", {},
    h("thead", {}, h("tr", {}, h("th", {}, "Wysłano"), form.questions.map((q) => h("th", {}, q.title || "Pytanie bez treści")), h("th", {}, h("span", { class: "offscreen" }, "Usuwanie")))),
    h("tbody", {}, [...responses].reverse().map((r) => h("tr", {}, h("td", {}, when(r.sent)), form.questions.map((q) => h("td", {}, asText(r.answers[q.id]))),
      h("td", {}, h("button", { class: "square", "aria-label": "Usuń zgłoszenie z " + when(r.sent), onclick: () =>
        confirmDialog("Usunąć to zgłoszenie?", "Tego nie da się cofnąć.", "Usuń zgłoszenie", async () => {
          try { await api.removeResponse(form.id, r.id); toast("Zgłoszenie usunięte"); } catch (err) { toast(err.message); }
          resultsPanel(root, form);
        }) }, icon("trash")))))))));
}

function csv(form, responses) {
  // Średnik, bo tak polski Excel dzieli kolumny. Apostrof chroni przed formułami wpisanymi przez kogoś obcego.
  const cell = (v) => {
    let s = asText(v);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return `"${s.replaceAll('"', '""')}"`;
  };
  return [["Wysłano", ...form.questions.map((q) => q.title)], ...responses.map((r) => [when(r.sent), ...form.questions.map((q) => r.answers[q.id])])]
    .map((row) => row.map(cell).join(";")).join("\r\n");
}

function download(form, responses) {
  const url = URL.createObjectURL(new Blob(["\ufeff" + csv(form, responses)], { type: "text/csv;charset=utf-8" }));
  h("a", { href: url, download: (form.title.replace(/[\\/:*?"<>|]/g, "").trim() || "odpowiedzi") + ".csv" }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
