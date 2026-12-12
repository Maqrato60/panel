# 📚 Community Bot – Pakiet Community Max

Bot Discord z **23 funkcjami** w jednym pakiecie. Napisany w Node.js (discord.js v14), wszystko po polsku, konfigurowany slash-komendami. Dane trzyma w pliku JSON, więc nie potrzebuje bazy danych.

| Kategoria | Funkcje | Komendy |
|---|---|---|
| 🎫 Tickety i obsługa | Tickety, Transcripty, Propozycje | `/tickety` `/transkrypt` `/propozycja` `/propozycje` |
| 🚫 Moderacja i bezpieczeństwo | Weryfikacja, Komendy Moderacyjne, Anty Link, Anty Reklama, Logi | `/weryfikacja` `/ban` `/unban` `/kick` `/wycisz` `/odcisz` `/ostrzez` `/ostrzezenia` `/usun-ostrzezenie` `/wyczysc` `/slowmode` `/zablokuj` `/odblokuj` `/antylink` `/antyreklama` `/logi` |
| 👋 Powitania i role | Powitania, Pożegnania, Reaction Role | `/powitania` `/pozegnania` `/reactionrole` |
| 🎉 Zaangażowanie społeczności | Konkursy, Ankiety, Zaproszenia, Boosty | `/konkurs` `/ankieta` `/zaproszenia` `/boosty` |
| 🎮 Rozrywka i aktywność | System Poziomów, Ostatnia Litera, Liczymy, Prywatne Kanały Głosowe | `/poziom` `/ranking` `/poziomy` `/ostatnia-litera` `/liczenie` `/kanaly-glosowe` `/glosowy` |
| 📊 Statystyki | Statystyki | `/statystyki` |
| ⚙️ Wygląd i automatyzacja | Embedy, Regulamin, Automatyczne Odpowiedzi | `/embed` `/regulamin` `/autoodpowiedzi` |

Do tego `/pomoc` z listą wszystkiego.

## 1. Utwórz bota w Discord Developer Portal

1. Wejdź na https://discord.com/developers/applications → **New Application**.
2. Zakładka **Bot**:
   - **Reset Token** → skopiuj token (pokazuje się tylko raz).
   - Włącz **Privileged Gateway Intents**: ✅ **Server Members Intent** i ✅ **Message Content Intent**.
3. Zakładka **OAuth2 → URL Generator**:
   - Scopes: `bot`, `applications.commands`
   - Bot Permissions: najprościej **Administrator**. Albo wybierz ręcznie: Manage Roles, Manage Channels, Manage Guild, Kick/Ban/Moderate Members, Manage Messages, Read Message History, Send Messages, Embed Links, Attach Files, Add Reactions, Connect, Move Members, View Channels.
   - Otwórz wygenerowany link i dodaj bota na serwer.
4. W ustawieniach serwera przeciągnij **rolę bota wyżej** niż role, które ma nadawać (weryfikacja, autorola, reaction role, nagrody za poziomy).

## 2. Uruchomienie

Wymagany Node.js 18.17 lub nowszy.

```bash
cd community-bot
npm install
cp .env.example .env      # wpisz DISCORD_TOKEN (opcjonalnie GUILD_ID)
npm start
```

Komendy rejestrują się same przy starcie. Z ustawionym `GUILD_ID` pojawiają się od razu na tym serwerze. Bez niego rejestrowane są globalnie i mogą potrzebować chwili.

`npm run check` sprawdza wszystkie moduły i definicje komend bez łączenia z Discordem.

### Pterodactyl

1. Utwórz serwer z eggiem **Node.js** (np. „Generic Node.js” z parkervcp/eggs).
2. Wgraj zawartość folderu `community-bot` (bez `node_modules`).
3. Ustaw plik startowy na `src/index.js`. Egg sam uruchomi `npm install`.
4. Utwórz plik `.env` z `DISCORD_TOKEN=...` albo ustaw zmienną środowiskową `DISCORD_TOKEN`.
5. Dane zapisują się w `data/db.json`. Rób jego kopię zapasową.

## 3. Szybka konfiguracja na serwerze

Wszystkie komendy konfiguracyjne wymagają uprawnień administracyjnych (domyślnie **Zarządzanie serwerem**).

```
/logi kanal #logi
/tickety konfiguracja kategoria:Tickety rola_obslugi:@Obsługa kanal_transkryptow:#transkrypty
/tickety panel kanal:#pomoc
/weryfikacja panel rola:@Zweryfikowany tryb:Captcha kanal:#weryfikacja
/powitania ustaw kanal:#witamy
/powitania autorola rola:@Członek
/pozegnania ustaw kanal:#witamy
/propozycje kanal #propozycje
/antylink wlacz
/antyreklama wlacz
/boosty ustaw kanal:#ogólny
/zaproszenia kanal kanal:#zaproszenia
/poziomy nagroda-dodaj poziom:10 rola:@Aktywny
/liczenie ustaw kanal:#liczymy
/ostatnia-litera ustaw kanal:#ostatnia-litera
/kanaly-glosowe stworz
/statystyki kanaly
/regulamin edytuj
/regulamin wyslij kanal:#regulamin rola_po_akceptacji:@Członek
/reactionrole panel tytul:Wybierz role
/reactionrole dodaj wiadomosc_id:<ID> emoji:🎮 rola:@Gracz
/autoodpowiedzi dodaj wyzwalacz:ip odpowiedz:Nasze IP to play.example.pl
```

### 🔐 Uprawnienia do komend

Uprawnienia sprawdza bot, więc w Discordzie wszystkie komendy są widoczne dla wszystkich. Wyjątkiem jest `/permisje`, którą widzą tylko administratorzy. Kiedy ktoś bez uprawnień użyje komendy, dostaje komunikat widoczny tylko dla niego.

| Komenda | Działanie |
|---|---|
| `/permisje zezwol komenda:ban rola:@Moderator` | Od teraz `/ban` mogą używać **tylko** dozwolone role i administratorzy, nawet bez uprawnienia „Banowanie” w Discordzie |
| `/permisje zablokuj komenda:poziom rola:@Wyciszony` | Ta rola nie może używać komendy |
| `/permisje usun komenda:ban rola:@Moderator` | Usuwa rolę z reguł komendy |
| `/permisje reset komenda:ban` | Przywraca domyślne uprawnienia (np. „Banowanie członków” dla `/ban`) |
| `/permisje lista` | Pokazuje, kto może używać każdej komendy |

Kolejność sprawdzania: administrator może wszystko, potem działa blokada roli, potem lista dozwolonych ról, a na końcu domyślne uprawnienie komendy.

### Zmienne w wiadomościach

W powitaniach, pożegnaniach, boostach i auto-odpowiedziach można używać zmiennych:
`{user}` (wzmianka), `{user.name}`, `{user.tag}`, `{user.id}`, `{server}`, `{memberCount}`. `\n` oznacza nową linię.

## Jak działają poszczególne funkcje

- **Tickety**: użytkownik klika przycisk na panelu i wpisuje powód. Bot tworzy prywatny kanał `ticket-0001`, widoczny tylko dla autora i obsługi, z przyciskami *Zamknij* i *Przejmij*. Przy zamknięciu tworzy transkrypt HTML i wysyła go na kanał transkryptów oraz autorowi w DM.
- **Transkrypty**: `/transkrypt` tworzy plik HTML z historią dowolnego kanału, w wyglądzie przypominającym Discorda.
- **Propozycje**: każda propozycja dostaje osobną wiadomość z głosowaniem 👍/👎 i wątkiem do dyskusji. Administracja akceptuje albo odrzuca ją z uzasadnieniem, a autor dostaje powiadomienie.
- **Weryfikacja**: przycisk albo captcha z zadaniem matematycznym. Po przejściu użytkownik dostaje rolę.
- **Moderacja**: ban, kick, timeout i ostrzeżenia z historią, czyszczenie kanału, tryb powolny, blokada kanału. Bot sprawdza hierarchię ról, wysyła ukaranemu DM i zapisuje akcję w logach.
- **Anty Link**: usuwa linki spoza listy dozwolonych domen. Moderatorzy i zwolnione role są pomijani.
- **Anty Reklama**: usuwa zaproszenia na inne serwery Discord (także dopisane edycją). Zaproszenia na własny serwer przepuszcza.
- **Logi**: usunięte i edytowane wiadomości, wejścia i wyjścia, zmiany ról i pseudonimów, kanały, role, kanały głosowe.
- **Reaction Role**: prawdziwe reakcje na wiadomościach. Kliknięcie nadaje rolę, ponowne ją zdejmuje.
- **Konkursy**: przycisk udziału, losowanie po czasie (działa także po restarcie bota), reroll.
- **Ankiety**: do 10 opcji, jeden lub wielokrotny wybór, paski wyników na żywo, opcjonalny limit czasu.
- **Zaproszenia**: bot ustala, kto kogo zaprosił. Liczy dołączenia, wyjścia, fałszywe zaproszenia (konta młodsze niż 7 dni) i bonusy, prowadzi ranking.
- **Boosty**: podziękowanie na wybranym kanale za każdy nowy boost.
- **System Poziomów**: 15–25 XP za wiadomość, nie częściej niż raz na minutę. Ogłasza awanse, nadaje role za poziomy, ma `/ranking`.
- **Ostatnia Litera**: każde słowo musi zaczynać się na ostatnią literę poprzedniego. Bot pilnuje powtórzeń i kolejności graczy. Gdy słowo kończy się na ą, ę, ń lub y, liczy się wcześniejsza litera.
- **Liczymy**: kolejne liczby. Pomyłka albo pisanie dwa razy z rzędu oznacza start od 1. Bot zapamiętuje rekord.
- **Prywatne Kanały Głosowe**: wejście na „➕ Stwórz kanał” tworzy Twój własny kanał. Zarządzasz nim przez `/glosowy` (nazwa, limit, blokada, wyrzucanie, przekazanie). Pusty kanał znika sam.
- **Statystyki**: `/statystyki serwer` oraz kanały-liczniki (członkowie, ludzie, boty, boosty) odświeżane co 10 minut.
- **Embedy**: formularz do tworzenia i edytowania embedów (tytuł, treść, kolor, obrazek, stopka).
- **Regulamin**: gotowy szablon, edycja w formularzu, publikacja z opcjonalnym przyciskiem „Akceptuję”, który daje rolę.
- **Automatyczne Odpowiedzi**: bot odpowiada na frazy w trybie „zawiera”, „dokładnie” albo „zaczyna się od”. Na kanałach gier nie odpowiada.

## Struktura projektu

```
src/
  index.js            – klient, ładowanie modułów, rejestracja komend, obsługa interakcji
  lib/db.js           – baza JSON (zapis z opóźnieniem, atomowy)
  lib/utils.js        – embedy, czas, zmienne, logi
  lib/transcript.js   – generator transkryptów HTML
  lib/automod.js      – wspólne funkcje Anty Link i Anty Reklama
  features/*.js       – jedna funkcja = jeden plik
scripts/check.js      – walidacja bez łączenia z Discordem
```

Nową funkcję dodajesz jako plik w `src/features/`, który eksportuje `{ name, commands, components, events, init }`. Bot załaduje go sam.
