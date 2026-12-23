// Gotowe formularze do wyboru przy tworzeniu nowego.
import { emptyForm } from "./edytor.js";

const q = (id, type, title, more = {}) => ({ id, type, title, help: "", required: false, ...more });

export const TEMPLATES = [
  { name: "Pusty formularz", about: "Zaczynasz od jednego pytania.", make: emptyForm },
  { name: "Gra w Among Us", about: "Zapisy z nickiem, kolorem, terminami i mapami.", make: () => fetch(new URL("among-us.json", import.meta.url)).then((r) => r.json()) },
  { name: "Zapisy na spotkanie", about: "Limit miejsc, lista rezerwowa i pytanie, które pojawia się w razie potrzeby.", make: () => ({
    ...emptyForm(), title: "Zapisy na spotkanie", theme: "woda", limit: 20, reserve: true, confirmation: "Do zobaczenia! Otwórz link jeszcze raz, żeby sprawdzić szczegóły.",
    questions: [
      q("imie", "short", "Jak masz na imię?", { required: true }),
      q("przyjde", "single", "Czy zabierasz kogoś ze sobą?", { required: true, options: ["Nie, będę sam lub sama", "Tak"], other: false }),
      q("ile", "number", "Ile osób przyjdzie z Tobą?", { required: true, min: 1, max: 5, when: { id: "przyjde", value: "Tak" } }),
      q("jedzenie", "multi", "Czego nie jesz?", { options: ["Mięsa", "Glutenu", "Nabiału", "Orzechów"], other: true }),
      q("uwagi", "long", "Coś jeszcze?"),
    ],
  }) },
  { name: "Ankieta z opiniami", about: "Ocena, najlepsza rzecz i pomysły na poprawę.", make: () => ({
    ...emptyForm(), title: "Jak Ci się podobało?", theme: "koral", confirmation: "Dzięki za opinię!",
    questions: [
      q("ocena", "scale", "Jak oceniasz całość?", { required: true, min: 1, max: 5, minLabel: "Słabo", maxLabel: "Świetnie" }),
      q("najlepsze", "long", "Co podobało Ci się najbardziej?"),
      q("poprawa", "long", "Co można poprawić?"),
      q("znowu", "single", "Weźmiesz udział następnym razem?", { options: ["Tak", "Może", "Nie"], other: false }),
    ],
  }) },
];
