# AeroKonstrukt

Gra na Roblox, w której prowadzisz firmę produkującą statki powietrzne: drony,
helikoptery i samoloty. Wybierasz lokalizację siedziby, budujesz fabryki i linie
produkcyjne, podpisujesz kontrakty z klientami i dbasz o reputację, która
odblokowuje coraz większe maszyny.

## Rozgrywka (etap 1)

- **Siedziba i fabryki** — 6 lokalizacji (PL, CZ, LT, FR, DE) różniących się kosztem
  budowy, szybkością produkcji, ceną materiałów, płacami, podatkiem i liczbą linii.
  Pierwsza hala jest darmowa i staje się siedzibą (od niej liczony jest podatek).
- **Produkcja** — każda linia ma kolejkę jednego modelu. Materiały płacisz z góry,
  anulowanie zwraca 50%. Produkcja biegnie także, gdy nie grasz. Pełny magazyn
  wstrzymuje linię.
- **Modele** — 9 maszyn: drony (Wróbel, Pelikan, Żuraw, Sokół), helikoptery
  (Osa, Kondor) i samoloty (Jaskółka, Albatros, Orlik). Większe wymagają reputacji.
- **Kontrakty** — oferty od fikcyjnych klientów: zaliczka przy podpisaniu, płatność
  za każdą dostarczoną sztukę, premia 10% w regionie, gdzie masz fabrykę, kara
  i utrata reputacji po terminie. Reputacja zwiększa też limit aktywnych kontraktów.
- **Ekonomia** — utrzymanie fabryk i linii co „miesiąc” (60 s gry, tylko online),
  sprzedaż na wolnym rynku po 65% ceny bazowej, podatek wg siedziby.

## Rozgrywka (etap 2)

- **Badania** — 12 technologii w gałęziach Produkcja, Logistyka, Handel, Konstrukcja,
  Napęd i Awionika: szybsza produkcja, tańsze materiały, większy magazyn, więcej
  kontraktów naraz i nowe podzespoły. Laboratorium prowadzi jedno badanie naraz.
- **Własne modele** — w biurze konstrukcyjnym łączysz model bazowy z podzespołami
  (napęd, awionika, konstrukcja). Projekt ma własny czas budowy, koszt i jakość;
  pasuje do kontraktów na model bazowy, a każdy punkt jakości to +1% zapłaty.
- **Konkurencja** — czterech fikcyjnych rywali rośnie razem z Tobą i podbiera oferty
  z tablicy. **Przetargi**: duże zamówienia z licytacją ceny; wygrywa najlepszy
  bilans ceny, reputacji i jakości projektu. Ranking firm według wartości.
- **Fabryka 3D** — każdy gracz dostaje działkę z halami (po jednej na fabrykę),
  liniami z aktualnie budowaną maszyną, lampkami stanu i płytą z gotowymi maszynami.

## Aktualizacja 27.12.2026 — Osiągnięcia

- Nowa zakładka **Osiągnięcia**: 18 celów, od pierwszej maszyny po fabrykę
  w każdej lokalizacji, 1000 reputacji i 20 mln zł przychodu.
- Za każde osiągnięcie jednorazowa nagroda w gotówce (bez podatku) i często
  reputacji. Paski postępu pokazują, ile brakuje; najbliższe cele są na górze.
- Starzy gracze od razu dostaną osiągnięcia, na które już zapracowali.

## Aktualizacja 20.12.2026 — Wydarzenia rynkowe

- Co 5–10 minut gry na rynku dzieje się coś nowego: **boom na drony**, akcja
  ratunkowa (helikoptery), rozbudowa flot (samoloty), targi lotnicze, niedobór
  aluminium, dotacje, strajk przewoźników, pokaz automatyki albo spowolnienie.
- Wydarzenie trwa 2,5–4 minuty i zmienia ceny kontraktów i rynku, koszt
  materiałów albo tempo produkcji. Baner nad zakładkami pokazuje, ile zostało.
- Dobre wydarzenie to okazja: zleć produkcję w dotacjach, sprzedawaj w boomie.

## Aktualizacja 13.12.2026 — Bank i kredyty

- Nowa zakładka **Bank** z trzema ofertami: kredyt obrotowy (10 rat), pomostowy
  (18 rat) i inwestycyjny (30 rat). Maks. 3 kredyty naraz.
- **Limit kredytowy** rośnie z wartością fabryk i linii oraz z reputacją; wysoka
  reputacja obniża też oprocentowanie (do −35%).
- Raty są stałe (annuitet) i pobierane co „miesiąc” razem z utrzymaniem. Gdy
  zabraknie pieniędzy, bank i tak ściąga ratę, a firma traci reputację.
- Wcześniejsza spłata całości z prowizją 1%. Bank nie pożycza firmom na minusie.
- Ranking firm liczy teraz wartość **po odjęciu długów**.

## Architektura

Serwer decyduje o wszystkim; klient wyświetla migawkę stanu i wysyła prośby.

```
src/shared/            → ReplicatedStorage.Shared
  Types.luau           typy wspólne (profil, kontrakt, migawka)
  Config.luau          wartości do strojenia
  Catalog.luau         lokalizacje, modele, klienci
  Format.luau          formatowanie pieniędzy i czasu
  Logic/               czysta logika (testowana poza Robloxem)
    Production, Economy, Contracts, Schema, Validate,
    Products (modele + projekty), Research, Tenders, Finance (kredyty),
    Events (wydarzenia rynkowe), Achievements (osiągnięcia)
src/server/            → ServerScriptService.Server
  init.server.luau     start w dwóch fazach (init → start), jawna kolejność
  Systems/
    Net                remote'y + limit wywołań na gracza
    PlayerData         DataStore: UpdateAsync, blokada sesji, autozapis, BindToClose, migracje
    StateSync          migawka stanu do klienta (łączona w obrębie klatki)
    Company            fabryki, linie, produkcja, rynek, utrzymanie
    ContractBoard      oferty, podpisywanie, dostawy, terminy
    Bank               kredyty: zaciąganie i wcześniejsza spłata
    Market             wydarzenia rynkowe (losowanie, start, koniec)
    Trophies           sprawdzanie osiągnięć i wypłata nagród
    Lab                badania i biuro konstrukcyjne (projekty)
    Competition        rywale AI, przetargi, przejmowanie ofert
    World              działki i hale 3D budowane z części
src/client/            → StarterPlayerScripts.Client
  Controllers/
    ClientState        ostatnia migawka, czas serwera, wywoływanie akcji
    GameUI             interfejs w zakładkach + ekran wyboru siedziby
tests/run.luau         testy logiki (`luau tests/run.luau`)
```

### Bezpieczeństwo

- Każda akcja klienta to `RemoteFunction` z limitem wywołań, `pcall` i walidacją
  typ → zakres → uprawnienie → wiarygodność. Ceny i parametry pochodzą wyłącznie
  z katalogu na serwerze.
- Liczby są sprawdzane pod kątem NaN, nieskończoności i ułamków; identyfikatory —
  długości i dozwolonych znaków.

### Zapis danych

- Jeden klucz na gracza (`u_<UserId>`), tylko `UpdateAsync` z ponowieniami.
- Blokada sesji (JobId + czas) chroni przed duplikacją przy przeskakiwaniu między
  serwerami; nieudane wczytanie wyrzuca gracza zamiast nadpisać dane pustym profilem.
- W Studio bez dostępu do API gra działa na profilu tymczasowym (widać ostrzeżenie).
  Aby testować zapis w Studio: Game Settings → Security → Enable Studio Access to API Services.

## Uruchomienie

1. Narzędzia: `rokit install` (Rojo, Selene, StyLua, luau-lsp).
2. `rojo serve`, a w Roblox Studio połącz się wtyczką Rojo.
3. Albo zbuduj plik miejsca: `rojo build -o AeroKonstrukt.rbxlx`.

## Sprawdzenia (to samo robi CI)

- Format: `stylua --check src tests`
- Lint: `selene generate-roblox-std` (raz), potem `selene src`
- Typy: `rojo sourcemap -o sourcemap.json` i
  `luau-lsp analyze --definitions=globalTypes.d.luau --sourcemap=sourcemap.json src`
- Testy logiki: `luau tests/run.luau`

## Dalsze etapy

Certyfikacja i loty testowe, kredyty, awarie i serwis, rynek części, wspólne
przetargi wielu graczy, animowane linie produkcyjne.
