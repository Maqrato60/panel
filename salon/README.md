# Aurelia: strona i system rezerwacji dla salonu urody

Przykładowy projekt: strona salonu z własnym systemem rezerwacji online i panelem dla obsługi.
Wszystkie dane (nazwa, adres, zespół, opinie, ceny) są przykładowe.

## Co potrafi

**Aplikacja dla klientek** (`/app.html`, instalowana z przycisku „Pobierz aplikację” na stronie)
- instaluje się na Androidzie, iPhonie i komputerze (PWA): własna ikona, pełny ekran, otwiera się też bez internetu
- zakładki: Start (najbliższa wizyta, szybki wybór zabiegu), Rezerwuj, Wizyty (nadchodzące i historia), Profil
- zapamiętane dane klientki, dodawanie wizyty po kodzie, „Zarezerwuj ponownie”
- przyciski „Zarezerwuj” w cenniku na stronie otwierają aplikację od razu z wybranym zabiegiem

**Rezerwacja**
- rezerwacja w 4 krokach: zabieg → specjalistka (lub „dowolna”) → dzień i godzina → dane
- wolne terminy liczone na żywo z grafiku każdej specjalistki, długości zabiegu, zajętych wizyt i blokad
- kod rezerwacji, link „Dodaj do Kalendarza Google”
- sprawdzenie i bezpłatne odwołanie wizyty (kod + telefon, do 24 h przed wizytą)

**Dla salonu** (`/#panel`, link w stopce)
- kalendarz dnia z kolumną dla każdej specjalistki, godzinami pracy i linią „teraz”
- lista rezerwacji z wyszukiwarką i filtrami
- statusy: potwierdzona, zakończona, nieobecność, odwołana; notatki do wizyt
- ręczne dodawanie rezerwacji (np. telefonicznych)
- blokady czasu (urlop, szkolenie, przerwa) dla jednej osoby albo całego salonu
- podsumowanie: wizyty i przychód dziś, najbliższe 7 dni, odsetek odwołań

**Zabezpieczenia**
- serwer sprawdza każdy termin jeszcze raz przy zapisie, więc dwie osoby nie zarezerwują tej samej godziny
- logowanie do panelu hasłem, sesja w ciasteczku HttpOnly, limit prób logowania
- limit rezerwacji z jednego adresu IP, pułapka na boty, walidacja wszystkich pól

## Uruchomienie

Wymaga Node.js 18 lub nowszego. Bez instalowania pakietów:

```bash
ADMIN_PASSWORD=twoje-haslo node server.js
```

Strona: http://localhost:3000, aplikacja: http://localhost:3000/app.html, panel: http://localhost:3000/#panel

Instalacja aplikacji z telefonu wymaga HTTPS (na `localhost` działa bez niego).

Albo w Dockerze:

```bash
docker build -t aurelia .
```

```bash
docker run -d -p 3000:3000 -e ADMIN_PASSWORD=twoje-haslo -v aurelia-data:/data aurelia
```

### Ustawienia (zmienne środowiskowe)

| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `ADMIN_PASSWORD` | hasło do panelu salonu | `aurelia` (zmień!) |
| `PORT` | port serwera | `3000` |
| `DATA_DIR` | folder z bazą rezerwacji (`db.json`) | `./data` |
| `WEBHOOK_URL` | adres, na który trafia każda nowa i odwołana rezerwacja (JSON) | brak |

`WEBHOOK_URL` pozwala podłączyć SMS-y i e-maile bez zmian w kodzie, np. przez Make, Zapier albo n8n
(SMSAPI, Twilio, Gmail). Bez niego powiadomienia są tylko zapisywane w logu serwera.

## Zmiana zabiegów, cen i grafiku

Wszystko jest w jednym pliku: `public/shared.js`.
- `SERVICES`: zabiegi, czas trwania, ceny
- `STAFF`: specjalistki, ich zabiegi (`skills`) i godziny pracy w poszczególne dni
- `SALON`: godziny otwarcia, co ile minut zaczynają się wizyty, jak daleko w przód można rezerwować, termin odwołania

Strona i serwer korzystają z tego samego pliku, więc zmiana działa wszędzie od razu.

## Tryby działania strony

Strona sama wykrywa, gdzie działa:
- **serwer** (`node server.js`): pełny system, wspólna baza dla wszystkich
- **link na claude.ai**: rezerwacje zapisują się we wbudowanej bazie linku. Rezerwować i wchodzić do panelu mogą właściciel oraz osoby z prawem edycji
- **plik otwarty bez serwera**: tryb podglądu, dane w pamięci przeglądarki (hasło do panelu: `demo`)

Instalacja aplikacji działa tylko w trybie serwera; na claude.ai aplikację można otworzyć i używać, ale nie zainstalować.

## Aplikacja na telefon (Android i iPhone)

Prawdziwa aplikacja instalowana na telefonie, z ikoną Aurelii i ekranem startowym. Jest w folderze `mobile/` i zbudowano ją na Capacitorze z tego samego kodu co `public/app.html`.

**Android:** po każdej zmianie w `salon/` GitHub Actions (`.github/workflows/salon-android.yml`) buduje plik `aurelia.apk`. Plik trafia do wydania `aurelia-android-latest`, a przycisk „Pobierz na Androida” na stronie prowadzi właśnie do niego.

- Żeby aplikacja łączyła się z serwerem salonu, ustaw w repozytorium (Settings → Secrets and variables → Actions → Variables) zmienne `AURELIA_API_URL` (np. `https://aurelia.pl/`) i `AURELIA_SITE_URL`. Możesz też podać je przy ręcznym uruchomieniu workflow. Bez nich aplikacja działa w trybie podglądu i trzyma dane w telefonie.
- Serwer pozwala aplikacji korzystać z publicznego API (CORS dla `https://localhost` i `capacitor://localhost`). Panel salonu zostaje dostępny tylko ze strony.
- Plik APK instaluje się bezpośrednio: telefon zapyta o zgodę na instalację z „nieznanego źródła”.

Budowanie lokalne (wymaga Android Studio / Android SDK i Javy 21):

```bash
cd mobile && npm ci && AURELIA_API_URL=https://aurelia.pl/ npm run sync && npx cap open android
```

**iPhone:** `npx cap add ios && npx cap open ios`. Do tego potrzebny jest Mac z Xcode.

**Sklepy:** do Google Play i App Store potrzebne są konta deweloperskie salonu: Google Play (jednorazowo 25 USD) i Apple (99 USD rocznie). Do Google Play wysyła się podpisany plik `.aab` (`./gradlew bundleRelease`), do App Store archiwum z Xcode.

## Przed wdrożeniem dla prawdziwego salonu

- podmień przykładowe dane w `public/shared.js` i `public/index.html` (nazwa, adres, telefon, opinie, zespół)
- ustaw silne `ADMIN_PASSWORD` i uruchom za HTTPS (np. Caddy albo nginx z Let's Encrypt)
- dodaj prawdziwy regulamin i politykę prywatności (RODO: strona zbiera imię, telefon i e-mail)
- rób kopię zapasową pliku `data/db.json`
