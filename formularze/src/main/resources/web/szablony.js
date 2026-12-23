// Gotowe formularze do wyboru przy tworzeniu nowego.
import { emptyForm } from "./edytor.js";

const q = (id, type, title, more = {}) => ({ id, type, title, help: "", required: false, ...more });

const pick = (id, type, title, options, more) => q(id, type, title, { options, other: false, ...more });
const must = { required: true };
// Szablon z własnym wyglądem. Reszta ustawień jest taka jak w pustym formularzu.
const themed = (theme, name, about, form) => ({ name, about, theme, make: () => ({ ...emptyForm(), theme, ...form() }) });

export const TEMPLATES = [
  { name: "Pusty formularz", theme: "slonce", about: "Zaczynasz od jednego pytania.", make: emptyForm },
  { name: "Gra w Among Us", theme: "statek", about: "Zapisy z nickiem, kolorem, terminami i mapami.", make: () => fetch(new URL("among-us.json", import.meta.url)).then((r) => r.json()) },
  { name: "Zapisy na spotkanie", theme: "woda", about: "Limit miejsc, lista rezerwowa i pytanie, które pojawia się w razie potrzeby.", make: () => ({
    ...emptyForm(), title: "Zapisy na spotkanie", theme: "woda", limit: 20, reserve: true, confirmation: "Do zobaczenia! Otwórz link jeszcze raz, żeby sprawdzić szczegóły.",
    questions: [
      q("imie", "short", "Jak masz na imię?", { required: true }),
      q("przyjde", "single", "Czy zabierasz kogoś ze sobą?", { required: true, options: ["Nie, będę sam lub sama", "Tak"], other: false }),
      q("ile", "number", "Ile osób przyjdzie z Tobą?", { required: true, min: 1, max: 5, when: { id: "przyjde", value: "Tak" } }),
      q("jedzenie", "multi", "Czego nie jesz?", { options: ["Mięsa", "Glutenu", "Nabiału", "Orzechów"], other: true }),
      q("uwagi", "long", "Coś jeszcze?"),
    ],
  }) },
  { name: "Ankieta z opiniami", theme: "koral", about: "Ocena, najlepsza rzecz i pomysły na poprawę.", make: () => ({
    ...emptyForm(), title: "Jak Ci się podobało?", theme: "koral", confirmation: "Dzięki za opinię!",
    questions: [
      q("ocena", "stars", "Jak oceniasz całość?", { required: true, min: 1, max: 5 }),
      q("najlepsze", "long", "Co podobało Ci się najbardziej?"),
      q("poprawa", "long", "Co można poprawić?"),
      q("znowu", "single", "Weźmiesz udział następnym razem?", { options: ["Tak", "Może", "Nie"], other: false }),
    ],
  }) },
  themed("klocki", "Serwer Minecraft", "Nick, wersja gry, rola i zasady serwera.", () => ({
    title: "Zapisy na serwer Minecraft", description: "Wspólny świat dla naszej ekipy. Zapisz się, a organizator poda adres serwera.", limit: 20, reserve: true, crew: "nick", button: "Dołączam",
    confirmation: "Masz zgłoszenie. Otwórz ten link jeszcze raz, żeby sprawdzić adres serwera.",
    questions: [
      q("nick", "short", "Jaki masz nick w Minecrafcie?", { ...must, maxLength: 20, help: "Dokładnie taki jak w grze, bo trafi na listę wpuszczonych osób." }),
      pick("wersja", "single", "W którą wersję grasz?", ["Java Edition", "Bedrock (telefon, konsola, Windows)", "Mam obie"], must),
      pick("tryb", "rank", "Które tryby lubisz najbardziej?", ["Survival", "Tryb kreatywny", "Minigry", "Hardcore"]),
      pick("rola", "multi", "Co chcesz robić na serwerze?", ["Budować", "Kopać i zbierać surowce", "Robić maszyny z redstone", "Zwiedzać i walczyć", "Hodować i uprawiać"], { ...must, pickMax: 3 }),
      pick("mody", "single", "Czy umiesz zainstalować mody?", ["Tak", "Nie, pomóżcie mi", "Wolę grać bez modów"]),
      pick("dni", "multi", "Kiedy zwykle grasz?", ["W tygodniu po południu", "W tygodniu wieczorem", "W weekend"], must),
      pick("zasady", "multi", "Zasady serwera", ["Nie niszczę cudzych budowli i nie zabieram cudzych rzeczy"], must),
      q("pomysl", "long", "Co zbudujemy najpierw?"),
    ],
  })),
  themed("tor", "Wspólna gra w Roblox", "Nick, ulubione rodzaje gier i terminy.", () => ({
    title: "Gramy razem w Roblox", description: "Zbieramy ekipę na wspólne granie. Wybierz, w co chcesz zagrać.", crew: "nick", button: "Gram",
    questions: [
      q("nick", "short", "Jaka jest Twoja nazwa użytkownika w Roblox?", { ...must, maxLength: 20, help: "Nazwa po znaku @, żeby dało się dodać Cię do znajomych." }),
      pick("sprzet", "single", "Na czym grasz?", ["Komputer", "Telefon lub tablet", "Konsola"], must),
      pick("gry", "rank", "W co zagramy?", ["Tor przeszkód", "Tycoon", "Chowanego", "Symulator", "Walka drużynowa"]),
      q("wlasna", "short", "Masz swoją ulubioną grę? Podaj jej nazwę"),
      pick("dni", "multi", "Kiedy możesz grać?", ["Piątek", "Sobota", "Niedziela"], must),
      pick("glos", "single", "Jak się słyszymy?", ["Rozmowa głosowa", "Tylko czat"], must),
    ],
  })),
  themed("arena", "Turniej e-sportowy", "Drużyna albo solo, ranga i regulamin.", () => ({
    title: "Zapisy do turnieju", description: "Zagraj solo albo z drużyną. Drabinkę rozlosujemy po zamknięciu zapisów.", limit: 16, reserve: true, crew: "nazwa", button: "Zgłaszam się",
    questions: [
      pick("forma", "single", "Jak startujesz?", ["Solo, szukam drużyny", "Z gotową drużyną"], must),
      q("nazwa", "short", "Nick albo nazwa drużyny", { ...must, maxLength: 30 }),
      q("kontakt", "email", "E-mail do kontaktu", must),
      q("ranga", "short", "Jaką masz rangę?", { help: "Pomoże ułożyć wyrównane drużyny." }),
      q("druzyna", "page", "Twoja drużyna", { when: { id: "forma", value: "Z gotową drużyną" } }),
      q("sklad", "long", "Wypisz nicki całego składu", { ...must, help: "Każdy nick w osobnym wierszu." }),
      q("rezerwowi", "number", "Ilu macie rezerwowych?", { min: 0, max: 5 }),
      q("koniec", "page", "Regulamin"),
      pick("regulamin", "multi", "Potwierdź zasady", ["Gramy bez cheatów", "Będę 15 minut przed meczem"], { ...must, pickMin: 2 }),
    ],
  })),
  themed("plansza", "Wieczór planszówek", "Kto przyjdzie, w co gramy i co przyniesie.", () => ({
    title: "Wieczór planszówek", description: "Spotykamy się przy stole. Napisz, w co chcesz zagrać i co przyniesiesz.", limit: 8, reserve: true, crew: "imie",
    questions: [
      q("imie", "short", "Jak masz na imię?", must),
      pick("typ", "rank", "Jakie gry lubisz najbardziej?", ["Strategiczne", "Imprezowe", "Kooperacyjne", "Karciane", "Logiczne"]),
      pick("dlugosc", "single", "Ile może trwać jedna gra?", ["Do 30 minut", "Do godziny", "Nawet cały wieczór"], must),
      q("gra", "short", "Jaką grę przyniesiesz?", { help: "Zostaw puste, jeśli żadnej." }),
      pick("przekaska", "select", "Co przyniesiesz do jedzenia?", ["Chipsy", "Owoce", "Ciasto", "Napoje", "Kanapki"], { cap: 2, help: "Każdą rzecz mogą wybrać najwyżej 2 osoby." }),
    ],
  })),
  themed("impreza", "Urodziny", "Potwierdzenie przybycia, jedzenie i muzyka.", () => ({
    title: "Zaproszenie na urodziny", description: "Świętujemy razem! Daj znać, czy będziesz.", button: "Wyślij odpowiedź", confirmation: "Dzięki za odpowiedź!",
    questions: [
      q("imie", "short", "Jak masz na imię?", must),
      pick("bede", "single", "Czy przyjdziesz?", ["Tak, będę", "Nie dam rady"], must),
      q("szczegoly", "page", "Super, że będziesz", { when: { id: "bede", value: "Tak, będę" } }),
      q("osoby", "number", "Ile osób przyjdzie razem z Tobą?", { min: 0, max: 5 }),
      pick("dieta", "multi", "Czego nie jesz?", ["Mięsa", "Glutenu", "Nabiału", "Orzechów"], { other: true }),
      pick("tort", "single", "Jaki tort wolisz?", ["Czekoladowy", "Owocowy", "Śmietankowy"]),
      q("piosenka", "short", "Jaka piosenka musi polecieć?"),
      q("zyczenia-strona", "page", "Na koniec"),
      q("zyczenia", "long", "Chcesz coś przekazać?"),
    ],
  })),
  themed("kino", "Wieczór filmowy", "Głosowanie na gatunek, termin i przekąski.", () => ({
    title: "Wieczór filmowy", description: "Wybierzmy razem, co oglądamy.", limit: 10, reserve: true, crew: "imie",
    questions: [
      q("imie", "short", "Jak masz na imię?", must),
      pick("gatunek", "rank", "Na co masz ochotę?", ["Komedia", "Horror", "Science fiction", "Przygodowy", "Animacja"]),
      q("film", "short", "Jaki film proponujesz?"),
      pick("wersja", "single", "Jak wolisz oglądać?", ["Z dubbingiem", "Z napisami", "Z lektorem", "Wszystko jedno"], must),
      pick("dzien", "multi", "Który wieczór Ci pasuje?", ["Piątek", "Sobota", "Niedziela"], must),
      pick("jedzenie", "multi", "Co jemy?", ["Popcorn solony", "Popcorn karmelowy", "Nachosy", "Pizza"], { pickMax: 2 }),
    ],
  })),
  themed("boisko", "Mecz piłki nożnej", "Pozycja, poziom i skład na boisko.", () => ({
    title: "Zapisy na mecz", description: "Gramy w piłkę. Pierwsze osoby mają pewne miejsce, reszta trafia na rezerwę.", limit: 14, reserve: true, crew: "imie", button: "Gram",
    questions: [
      q("imie", "short", "Imię i pierwsza litera nazwiska", must),
      pick("pozycja", "single", "Na jakiej pozycji grasz?", ["Bramkarz", "Obrońca", "Pomocnik", "Napastnik", "Gdzie trzeba"], must),
      q("poziom", "stars", "Jak oceniasz swoją grę?", { ...must, min: 1, max: 5, help: "Pomoże podzielić drużyny po równo." }),
      pick("przyniose", "multi", "Co możesz przynieść?", ["Piłkę", "Znaczniki", "Pompkę", "Wodę dla wszystkich"]),
      pick("dojazd", "single", "Jak dojedziesz?", ["Mam jak dojechać", "Potrzebuję podwózki", "Mogę kogoś zabrać"], must),
      q("miejsca", "number", "Ile osób zabierzesz?", { ...must, min: 1, max: 6, when: { id: "dojazd", value: "Mogę kogoś zabrać" } }),
    ],
  })),
  themed("biwak", "Biwak lub wycieczka", "Dojazd, sprzęt, jedzenie i zdrowie.", () => ({
    title: "Wspólny biwak", description: "Zbieramy ekipę na wyjazd. Dzięki odpowiedziom łatwiej wszystko zaplanować.", limit: 15, reserve: true, button: "Jadę",
    questions: [
      q("imie", "short", "Imię i nazwisko", must),
      q("telefon", "short", "Numer telefonu", { ...must, maxLength: 20 }),
      q("bliski", "short", "Do kogo dzwonić w razie potrzeby?", { ...must, help: "Imię i numer bliskiej osoby. Zobaczy je tylko organizator." }),
      q("sprzet-strona", "page", "Sprzęt i jedzenie"),
      pick("sprzet", "multi", "Co masz własnego?", ["Namiot", "Śpiwór", "Karimatę", "Latarkę", "Kuchenkę"]),
      q("wolne", "number", "Ile wolnych miejsc masz w namiocie?", { min: 0, max: 6, when: { id: "sprzet", value: "Namiot" } }),
      pick("jedzenie", "single", "Co jesz?", ["Wszystko", "Bez mięsa", "Tylko roślinne"], must),
      q("zdrowie", "long", "Czy organizator powinien wiedzieć o alergiach lub lekach?"),
      pick("trasa", "single", "Jaka trasa Ci odpowiada?", ["Spokojny spacer", "Kilka godzin marszu", "Im trudniej, tym lepiej"], must),
    ],
  })),
  themed("zamek", "Sesja RPG", "Postać, doświadczenie i styl gry.", () => ({
    title: "Zapisy na sesję RPG", description: "Mistrz gry szuka drużyny. Nie musisz znać zasad.", limit: 5, reserve: true, crew: "imie", button: "Ruszam na przygodę",
    questions: [
      q("imie", "short", "Jak mamy Cię nazywać?", must),
      pick("doswiadczenie", "single", "Czy grasz w RPG?", ["To mój pierwszy raz", "Mam za sobą kilka sesji", "Gram regularnie"], must),
      pick("klasa", "select", "Kim chcesz grać?", ["Wojownik", "Mag", "Łotrzyk", "Kapłan", "Łowca", "Bard"], { ...must, cap: 1, help: "Każdą klasę może wybrać jedna osoba." }),
      q("postac", "long", "Opisz swoją postać w kilku zdaniach", { maxLength: 600 }),
      pick("styl", "rank", "Co lubisz w sesjach?", ["Walka", "Rozmowy i odgrywanie", "Zagadki", "Odkrywanie świata"]),
      q("granice", "long", "Jakich tematów wolisz unikać?", { help: "Zobaczy to tylko organizator." }),
    ],
  })),
  themed("pizza", "Zamówienie pizzy", "Kto co je i ile kawałków zamówić.", () => ({
    title: "Zamawiamy pizzę", description: "Wybierz, co jesz. Zamówienie składamy po zamknięciu formularza.", button: "Zamawiam", confirmation: "Zapisane. Teraz tylko czekać na pizzę!",
    questions: [
      q("imie", "short", "Jak masz na imię?", must),
      pick("pizza", "multi", "Jaką pizzę jesz?", ["Margherita", "Pepperoni", "Szynka i pieczarki", "Hawajska", "Cztery sery", "Wegetariańska"], { ...must, pickMax: 2 }),
      q("kawalki", "number", "Ile kawałków zjesz?", { ...must, min: 1, max: 12 }),
      pick("sos", "multi", "Jakie sosy?", ["Czosnkowy", "Pomidorowy", "Ostry", "Bez sosu"]),
      pick("napoj", "select", "Co do picia?", ["Woda", "Cola", "Sok", "Nic"]),
      q("alergie", "short", "Masz alergię? Napisz na co"),
    ],
  })),
  themed("czat", "Rekrutacja na moderatora", "Doświadczenie, dostępność i zadanie na próbę.", () => ({
    title: "Szukamy moderatorów", description: "Pomóż dbać o nasz serwer. Odpowiedzi czyta tylko administracja.", button: "Wyślij podanie", once: true, confirmation: "Dzięki za zgłoszenie. Odezwiemy się na Discordzie.",
    questions: [
      q("nick", "short", "Jaki masz nick na Discordzie?", must),
      q("wiek", "number", "Ile masz lat?", { ...must, min: 13, max: 99 }),
      pick("czas", "single", "Ile czasu możesz poświęcić w tygodniu?", ["Do 3 godzin", "Od 3 do 7 godzin", "Ponad 7 godzin"], must),
      pick("byl", "single", "Czy byłeś lub byłaś już moderatorem?", ["Tak", "Nie"], must),
      q("gdzie", "long", "Gdzie i jak długo?", { ...must, when: { id: "byl", value: "Tak" } }),
      q("sytuacje", "page", "Co zrobisz, gdy...", { help: "Nie ma jednej dobrej odpowiedzi. Chcemy poznać Twoje podejście." }),
      q("klotnia", "long", "Dwie osoby kłócą się na czacie głosowym?", must),
      q("kolega", "long", "Twój znajomy łamie regulamin?", must),
      q("dlaczego", "long", "Dlaczego właśnie Ty?", { maxLength: 800 }),
    ],
  })),
  themed("ksiazki", "Wspólna nauka", "Przedmioty, poziom i kto komu pomoże.", () => ({
    title: "Uczymy się razem", description: "Dobierzemy grupy według przedmiotu i terminu.", crew: "imie",
    questions: [
      q("imie", "short", "Jak masz na imię?", must),
      pick("przedmiot", "multi", "Z czym potrzebujesz pomocy?", ["Matematyka", "Język polski", "Język angielski", "Fizyka", "Chemia", "Biologia", "Historia"], { ...must, other: true, pickMax: 3 }),
      pick("pomoge", "multi", "A w czym możesz pomóc innym?", ["Matematyka", "Język polski", "Język angielski", "Fizyka", "Chemia", "Biologia", "Historia"], { other: true }),
      q("temat", "long", "Jaki temat sprawia Ci największą trudność?"),
      q("sprawdzian", "date", "Kiedy masz najbliższy sprawdzian?"),
      pick("forma", "single", "Jak wolisz się uczyć?", ["Na żywo", "Przez internet", "Obojętnie"], must),
      pick("pora", "multi", "Kiedy masz czas?", ["Po szkole", "Wieczorem", "W weekend"], must),
    ],
  })),
];
