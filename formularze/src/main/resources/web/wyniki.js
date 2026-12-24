import { api, demo } from "./api.js";
import { engine } from "./silnik.js";
import { answersCount, asks, astronaut, COLORS, confirmDialog, copy, h, icon, saveFile, show, toast, when } from "./ui.js";

const number = (n) => n.toLocaleString("pl", { maximumFractionDigits: 1 });
const asText = (a) => (a == null ? "" : Array.isArray(a) ? a.join(", ") : String(a));

// Co 20 s sprawdza, czy przybyło zgłoszeń. Nie odświeża sama, żeby nie zgubić wylosowanych pokoi ani wyszukiwania.
function watch(root, form, known) {
  const mark = root.firstElementChild;
  const timer = setInterval(async () => {
    if (!mark.isConnected) return clearInterval(timer);
    if (document.hidden) return;
    const row = (await api.list(true).catch(() => [])).find((f) => f.id === form.id);
    if (!row || !mark.isConnected || row.responses === known) return;
    clearInterval(timer);
    mark.prepend(h("div", { class: "note fresh", role: "status" }, h("span", {}, row.responses > known ? `Nowe zgłoszenia: ${row.responses - known}` : "Lista zgłoszeń się zmieniła"),
      h("button", { onclick: () => resultsPanel(root, form) }, "Pokaż")));
  }, 20000);
}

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
    watch(root, form, 0);
    return;
  }
  show(root, h("div", { class: "results" },
    h("div", { class: "results-head" }, h("h1", {}, answersCount(responses.length)),
      h("div", { class: "row" },
        h("button", { class: "quiet", onclick: () => resultsPanel(root, form) }, "Odśwież"),
        !demo && h("button", { class: "quiet", onclick: () => print() }, "Drukuj"),
        demo ? h("button", { class: "quiet", onclick: () => copy(csv(form, responses), "Tabela skopiowana") }, "Kopiuj tabelę")
          : h("button", { class: "quiet", onclick: () => download(form, responses) }, "Pobierz do Excela"))),
    parts([["zgloszenia", "Zgłoszenia", table(root, form, responses)],
      ["podsumowanie", "Podsumowanie", summaries(form, responses, cpp)],
      ["losowanie", "Losowanie", draw(form, responses, cpp)]])));
  watch(root, form, responses.length);
}

// Trzy części zamiast jednej długiej strony. Wybraną pamiętamy do odświeżenia, a wydruk pokazuje wszystkie.
let shownPart = "zgloszenia";
function parts(list) {
  const ready = list.filter(([, , content]) => content);
  const current = ready.some(([key]) => key === shownPart) ? shownPart : "zgloszenia";
  const boxes = ready.map(([key, , content]) => h("div", { class: "part" + (key === current ? "" : " off") }, content));
  const buttons = ready.map(([key, label], k) => h("button", { class: "quiet", "aria-pressed": String(key === current), onclick: () => {
    shownPart = key;
    boxes.forEach((box, n) => box.classList.toggle("off", n !== k));
    buttons.forEach((button, n) => button.setAttribute("aria-pressed", String(n === k)));
  } }, label));
  return [h("div", { class: "parts", role: "group", "aria-label": "Co pokazać" }, buttons), boxes];
}

// Pytania bez odpowiedzi są zebrane w jednym wierszu, żeby nie zajmowały ekranu.
function summaries(form, responses, cpp) {
  const all = asked(form).map((q) => [q, responses.map((r) => r.answers[q.id]).filter((a) => a != null)]);
  const silent = all.filter(([, answers]) => !answers.length).map(([q]) => q.title || "Pytanie bez treści");
  return [all.filter(([, answers]) => answers.length).map(([q, answers]) => summary(q, answers, cpp)), daily(responses),
    silent.length > 0 && h("section", { class: "summary" }, h("h2", {}, "Jeszcze bez odpowiedzi"), h("ul", { class: "silent" }, silent.map((title) => h("li", {}, title))))];
}

const asked = (form) => form.questions.filter(asks);
const isReserve = (form, r, k) => form.limit > 0 && k >= form.limit && !!(form.reserve || r.reserve);

function summary(q, answers, cpp) {
  const content = q.type === "rank" ? rankSummary(q, answers, cpp)
    : q.options ? choiceSummary(q, answers, cpp)
    : q.type === "number" ? numberSummary(answers, cpp)
    : q.type === "scale" || q.type === "stars" ? scaleSummary(q, answers, cpp)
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

function rankSummary(q, answers, cpp) {
  const picks = answers.map((a) => [a].flat().map((o) => q.options.indexOf(o)).filter((k) => k >= 0));
  const points = cpp.ranking(picks, q.options.length), top = Math.max(...points);
  const rows = q.options.map((label, k) => ({ label, votes: points[k], best: top > 0 && points[k] === top })).sort((a, b) => b.votes - a.votes);
  return [bars(rows, top || 1), h("p", { class: "help" }, `Punkty: pierwsze miejsce daje ${q.options.length}, każde następne o jeden mniej.`)];
}

// Zgłoszenia dzień po dniu. Przy jednym dniu wykres nic nie mówi.
function daily(responses) {
  const days = new Map();
  for (const r of responses) {
    const day = new Date(r.sent).toLocaleDateString("pl", { weekday: "short", day: "numeric", month: "short" });
    days.set(day, (days.get(day) || 0) + 1);
  }
  if (days.size < 2) return null;
  const rows = [...days].slice(-14).map(([label, votes]) => ({ label, votes }));
  const top = Math.max(...rows.map((r) => r.votes));
  return h("section", { class: "summary" }, h("h2", {}, "Zgłoszenia dzień po dniu"), days.size > 14 && h("p", { class: "help" }, "Ostatnie 14 dni ze zgłoszeniami."),
    bars(rows.map((r) => ({ ...r, best: r.votes === top })), top));
}

function numberSummary(answers, cpp) {
  const values = answers.filter((v) => typeof v === "number");
  if (!values.length) return h("p", { class: "help" }, "Wcześniejsze odpowiedzi nie były liczbami, więc nie ma czego podsumować.");
  const s = cpp.numbers(values);
  return h("dl", { class: "numbers" }, [["Średnia", s.mean], ["Mediana", s.median], ["Najmniej", s.min], ["Najwięcej", s.max], ["Suma", s.sum]]
    .map(([label, value]) => h("div", {}, h("dt", {}, label), h("dd", {}, number(value)))));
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
  const people = nameQuestion ? responses.filter((r, k) => !isReserve(form, r, k) && typeof r.answers[nameQuestion.id] === "string") : [];
  if (people.length < 2) return null;
  const ship = form.theme === "statek";
  const word = ship ? "Pokój" : "Grupa";
  const size = h("input", { type: "number", id: "room-size", min: 2, max: 100, inputmode: "numeric", value: ship ? 10 : 4 });
  const result = h("div", { class: "rooms", role: "status" });
  function one() {
    const limit = Math.floor(2 ** 32 / people.length) * people.length;
    let n;
    do [n] = crypto.getRandomValues(new Uint32Array(1)); while (n >= limit); // bez tego pierwsze osoby miałyby minimalnie większą szansę
    const { answers } = people[n % people.length];
    show(result, h("div", { class: "winner" }, COLORS[answers[colorQuestion?.id]] && astronaut(answers[colorQuestion.id]), h("strong", {}, answers[nameQuestion.id])));
  }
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
    h("p", { class: "help" }, `Podzieli ${people.length === responses.length ? "wszystkich zapisanych" : "osoby z nickiem i miejscem na liście głównej"} losowo i po równo.`),
    h("div", { class: "row draw" }, h("label", { for: "room-size" }, ship ? "Najwięcej osób w pokoju" : "Najwięcej osób w grupie"), size, h("button", { onclick: run }, "Losuj składy"), h("button", { class: "quiet", onclick: one }, "Wylosuj jedną osobę")), result);
}

const isOrdered = (v) => typeof v === "number";

function table(root, form, responses) {
  const nameQuestion = form.questions.find((q) => q.id === form.crew && q.type === "short") || form.questions.find((q) => q.type === "short");
  const colorQuestion = form.questions.find((q) => q.type === "color");
  const present = h("p", { class: "present", role: "status" });
  const countPresent = () => { present.textContent = `Obecni: ${responses.filter((r) => r.here).length} z ${responses.length}`; };
  // Zapisuje obecność albo notatkę. Gdy się nie uda, pole wraca do poprzedniego stanu.
  async function mark(r, key, value, undo) {
    const before = r[key];
    r[key] = value;
    countPresent();
    try { await api.mark(form.id, r.id, { [key]: value }); } catch (err) { r[key] = before; undo(before); countPresent(); toast(err.message); }
  }
  const search = h("input", { type: "search", id: "search", placeholder: "Szukaj, np. nick lub kolor", "aria-label": "Szukaj w zgłoszeniach", autocomplete: "off", oninput: filter });
  const found = h("p", { class: "help", role: "status" });
  function filter() {
    const words = search.value.toLocaleLowerCase("pl").split(/\s+/).filter(Boolean);
    let count = 0;
    section.querySelectorAll("tbody tr").forEach((row) => {
      const text = ([...row.querySelectorAll("td:not(.more)")].map((td) => td.textContent).join(" ") + " " + row.querySelector(".jot").value).toLocaleLowerCase("pl");
      row.hidden = !words.every((w) => text.includes(w));
      if (!row.hidden) count++;
    });
    found.textContent = words.length ? `Pasuje: ${count} z ${responses.length}` : "";
  }
  // Kliknięcie nagłówka sortuje, drugie kliknięcie odwraca kolejność.
  let sorted = null, down = false;
  const order = h("select", { class: "order", "aria-label": "Sortuj według", onchange: () => { if (order.value) headings[order.value].querySelector("button").click(); } }, h("option", { value: "" }, "Sortuj według"));
  // Na telefonie nie ma nagłówków tabeli. Bez wybranej kolumny odwraca domyślną kolejność, od najnowszych.
  const flip = h("button", { class: "quiet", onclick: () => (sorted || headings[1]).querySelector("button").click() }, "Odwróć");
  const headings = [];
  const heading = (label, value) => {
    const th = h("th", {}, h("button", { class: "sort", onclick: () => {
      down = sorted === th ? !down : false;
      sorted = th;
      order.value = headings.indexOf(th);
      const list = rows.map((row) => ({ row, v: value(row.r) }));
      list.sort((a, b) => {
        const none = (a.v == null || a.v === "") - (b.v == null || b.v === ""); // puste zawsze na końcu
        if (none) return none;
        const result = isOrdered(a.v) && isOrdered(b.v) ? a.v - b.v : asText(a.v).localeCompare(asText(b.v), "pl", { numeric: true });
        return down ? -result : result;
      });
      section.querySelectorAll("th").forEach((el) => el.removeAttribute("aria-sort"));
      th.setAttribute("aria-sort", down ? "descending" : "ascending");
      section.querySelector("tbody").append(...list.map(({ row }) => row.el));
    } }, label));
    order.append(h("option", { value: headings.push(th) - 1 }, label));
    return th;
  };
  const rows = responses.map((r, k) => ({ r, reserve: isReserve(form, r, k) })).reverse();
  for (const row of rows) row.el = line(row);
  countPresent();
  const section = h("section", { class: "summary" }, h("h2", { class: "offscreen" }, "Wszystkie zgłoszenia"),
    h("div", { class: "row between" }, present, nameQuestion && h("button", { class: "quiet small", onclick: () => copy(responses.map((r) => r.answers[nameQuestion.id]).filter((n) => typeof n === "string").join("\n"), "Lista skopiowana") }, "Kopiuj listę osób")), h("div", { class: "find" }, search, h("div", { class: "orders" }, order, flip)), found, h("div", { class: "scroll", tabindex: "0", role: "region", "aria-label": "Tabela zgłoszeń" }, h("table", {},
    h("thead", {}, h("tr", {}, heading("Jest", (r) => (r.here ? 0 : 1)), heading("Wysłano", (r) => Date.parse(r.sent)), asked(form).map((q) => heading(q.title || "Pytanie bez treści", (r) => r.answers[q.id])), heading("Notatka", (r) => r.note), h("th", {}, h("span", { class: "offscreen" }, "Usuwanie")), h("th", { class: "more" }))),
    h("tbody", {}, rows.map((row) => row.el)))));
  return section;

  function line({ r, reserve }) {
    const named = !!nameQuestion && !!asText(r.answers[nameQuestion.id]); // bez nicku zwiniętą kartę na telefonie rozpoznaje się po dacie
    return h("tr", {}, h("td", { class: "key" }, h("input", { type: "checkbox", checked: r.here, "aria-label": "Jest na spotkaniu", onchange: (e) => mark(r, "here", e.target.checked, (v) => { e.target.checked = !!v; }) })),
      h("td", { class: "sent-at" + (named ? reserve ? " key" : "" : " key who") }, when(r.sent), r.edited && h("div", { class: "help" }, "poprawione"), reserve && h("div", { class: "help" }, "rezerwa")), asked(form).map((q) => h("td", { "data-label": q.title || "Pytanie bez treści", class: q === nameQuestion ? named ? "key who" : null : q === colorQuestion ? "key" : null }, asText(r.answers[q.id]))),
      h("td", { "data-label": "Notatka" }, h("input", { class: "jot", maxlength: 500, "aria-label": "Notatka, widoczna tylko dla Ciebie", value: r.note || "", onchange: (e) => mark(r, "note", e.target.value.trim(), (v) => { e.target.value = v || ""; }) })),
      h("td", {}, h("button", { class: "square", "aria-label": "Usuń zgłoszenie z " + when(r.sent), onclick: () =>
        confirmDialog("Usunąć to zgłoszenie?", "Tego nie da się cofnąć.", "Usuń zgłoszenie", async () => {
          try { await api.removeResponse(form.id, r.id); toast("Zgłoszenie usunięte"); } catch (err) { toast(err.message); }
          resultsPanel(root, form);
        }) }, icon("trash"))),
      h("td", { class: "key more" }, h("button", { class: "quiet small", "aria-expanded": "false", onclick: (e) => {
        const open = e.currentTarget.closest("tr").classList.toggle("open");
        e.currentTarget.setAttribute("aria-expanded", String(open));
        e.currentTarget.textContent = open ? "Zwiń" : "Szczegóły";
      } }, "Szczegóły")));
  }
}

function csv(form, responses) {
  // Średnik, bo tak polski Excel dzieli kolumny. Apostrof chroni przed formułami wpisanymi przez kogoś obcego.
  const cell = (v) => {
    if (typeof v === "number") return `"${String(v).replace(".", ",")}"`;
    let s = asText(v);
    if (/^[=+\-@\t\r]/.test(s)) s = "'" + s;
    return `"${s.replaceAll('"', '""')}"`;
  };
  return [["Wysłano", ...(form.limit > 0 ? ["Miejsce"] : []), ...asked(form).map((q) => q.title), "Obecność", "Notatka"],
    ...responses.map((r, k) => [when(r.sent), ...(form.limit > 0 ? [isReserve(form, r, k) ? "rezerwa" : String(k + 1)] : []), ...asked(form).map((q) => r.answers[q.id]), r.here ? "tak" : "", r.note])]
    .map((row) => row.map(cell).join(";")).join("\r\n");
}

function download(form, responses) {
  saveFile("\ufeff" + csv(form, responses), "text/csv;charset=utf-8", (form.title || "odpowiedzi") + ".csv");
}
