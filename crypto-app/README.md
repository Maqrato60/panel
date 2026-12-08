# KryptoPortfel 3.1

Aplikacja do kryptowalut instalowana na komputerze lub telefonie (PWA). Pozwala śledzić rynek i portfel, handlować na koncie demo albo na prawdziwym Binance, a także trzymać własny portfel BTC, ETH i BNB z kluczami tylko na Twoim urządzeniu.

> ⚠️ **Zacznij od sieci testowych.** Prawdziwy handel i własny portfel działają na prawdziwych pieniądzach. Najpierw przećwicz wszystko na **Binance Testnet** i w portfelu w trybie **testnet**. Kod portfela nie przeszedł audytu bezpieczeństwa, więc większe kwoty trzymaj na portfelu sprzętowym (Ledger, Trezor).

## Funkcje

| Zakładka | Co robi |
|---|---|
| **Przegląd** | Łączna wartość (transakcje, adresy i własny portfel), zysk/strata, wykres wartości w czasie, alokacja |
| **Rynek** | Top 100 kryptowalut na żywo, dominacja BTC, kurs USD/PLN, wzrosty i spadki, obserwowane ★, wykresy |
| **Handel** | **Konto demo** (wirtualne pieniądze) albo **Binance (prawdziwe)**: zlecenia rynkowe i z limitem, saldo, otwarte zlecenia, historia. Obsługuje też Binance Testnet |
| **Portfel** | **Własny portfel z kluczami:** tworzenie i odtwarzanie z frazy 12/24 słów, odbiór (QR), wysyłka BTC/ETH/BNB, tryb testnet |
| **Adresy** | Podgląd sald dowolnych adresów (BTC, ETH, BSC, SOL, LTC, DOGE), tylko do odczytu |
| **Transakcje / Alerty** | Ręczny zapis zakupów i sprzedaży, powiadomienia o cenach |
| **Ustawienia** | **Konto** (logowanie, synchronizacja, zmiana hasła), instalacja, aktualizacje, kopia zapasowa |

Po każdym wejściu pojawia się okno „Co nowego” ze zmianami portfela i rynku od ostatniej wizyty. Gdy wyjdzie nowa wersja aplikacji, wyświetla się pasek „Zaktualizuj teraz”.

## Uruchomienie

Potrzebny jest **Node.js 18+** (https://nodejs.org).

1. **Windows:** dwuklik `start.bat`. **macOS / Linux:** `./start.sh`. Możesz też ręcznie: `node serve.js`
2. Otwórz **http://localhost:8080** i kliknij **„⬇ Zainstaluj”**.

Serwer nasłuchuje tylko na `127.0.0.1` (Twój komputer). Zmienne środowiskowe:

| Zmienna | Domyślnie | Opis |
|---|---|---|
| `PORT` | `8080` | port |
| `HOST` | `127.0.0.1` | ustaw `0.0.0.0` tylko za HTTPS (reverse proxy) |
| `KP_DATA_DIR` | `./data` | folder z kontami i danymi (**rób jego kopię zapasową**) |

Docker (`Dockerfile`) serwuje tylko statyczne pliki: konta i Binance wtedy nie działają, a portfel i reszta tak.

## Instalator na komputer (jak Steam)

`KryptoPortfel-Setup-3.1.0.exe` to klasyczny kreator instalacji po polsku: powitanie, umowa licencyjna, wybór „tylko dla mnie / dla wszystkich”, wybór folderu, pasek postępu i na koniec „Uruchom KryptoPortfel”. Instalator tworzy skróty na Pulpicie i w Menu Start oraz wpis w **Ustawienia → Aplikacje** z deinstalatorem.

- Aplikacja ma **własne okno** (Electron) i **wbudowany serwer kont**, więc nie potrzeba Node.js ani `start.bat`.
- Dane są w `%APPDATA%\KryptoPortfel` (konta w `data\`, portfel i ustawienia w danych okna). **Odinstalowanie ich nie usuwa.**
- Instalator nie ma podpisu cyfrowego (certyfikat code signing jest płatny), więc Windows SmartScreen pokaże „System Windows ochronił ten komputer”. Kliknij wtedy **Więcej informacji → Uruchom mimo to**.

**Skąd wziąć instalator:**
- **Gotowy plik:** [pobierz/KryptoPortfel-Setup-3.1.0.exe](../pobierz/README.md)
- GitHub → zakładka **Actions** → workflow **„KryptoPortfel – instalatory”** → *Run workflow*. Po kilku minutach w sekcji *Artifacts* będą do pobrania wersje Windows (`.exe`), macOS (`.dmg`) i Linux (`.AppImage`). Wypchnięcie tagu `v3.1.0` dołączy je do wydania (Releases).
- Możesz też zbudować go samodzielnie:
  ```bash
  cd crypto-app/desktop
  npm ci
  npm run dist:win      # na Windowsie (na Linuksie potrzebny Wine)
  npm start             # uruchomienie bez instalacji
  ```
  Gotowy plik pojawi się w `crypto-app/desktop/dist/`. Grafiki instalatora (ikona, pasek boczny) i teksty (licencja, strona powitalna) są w `desktop/build/`.

## Konta i synchronizacja

- Konto zakładasz w aplikacji (👤 **Zaloguj** → *Załóż konto*). Hasło musi mieć min. 10 znaków.
- Transakcje, adresy, konto demo, alerty i obserwowane synchronizują się z serwerem. Po zalogowaniu na innym urządzeniu (przez ten sam serwer) dane się pojawią.
- Hasła są haszowane algorytmem **scrypt**. Sesja jest w ciasteczku HttpOnly/SameSite=Strict. Logowanie jest ograniczone (5 prób na 15 min). Dane leżą w `data/` z prawami 0600.
- Fraza własnego portfela **nigdy** nie jest wysyłana na serwer.

## Prawdziwy handel na Binance

1. Najpierw testnet: zaloguj się na https://testnet.binance.vision (konto GitHub) i wygeneruj klucz HMAC.
2. Na prawdziwym koncie: Binance → *Zarządzanie API* → utwórz klucz z uprawnieniami **Odczyt + Handel spot**. **Nie włączaj wypłat** (aplikacja odrzuci taki klucz). Najlepiej ogranicz klucz do swojego adresu IP.
3. W aplikacji: zaloguj się na konto, przejdź do **Handel → Binance (prawdziwe)**, wklej klucz i sekret.

Sekret jest szyfrowany AES-256-GCM kluczem wyprowadzonym z Twojego hasła do konta i nigdy nie wraca do przeglądarki. Zlecenia podpisuje serwer. Przed każdym zleceniem pojawia się okno potwierdzenia, a ilość i cena są zaokrąglane do reguł pary (LOT_SIZE, PRICE_FILTER, min. wartość).

## Własny portfel – bezpieczeństwo

- Standard **BIP39/BIP32**: BTC `m/84'/0'/0'/0/0` (bc1…), ETH i BNB `m/44'/60'/0'/0/0`. Tę samą frazę odtworzysz w Exodusie, Trezorze czy Ledgerze.
- Fraza jest szyfrowana Twoim hasłem portfela (PBKDF2-SHA256 600 000 iteracji + AES-256-GCM) i zapisana **tylko w tej przeglądarce**. Wyczyszczenie danych przeglądarki bez zapisanej frazy oznacza **utratę środków**.
- Każda wysyłka wymaga hasła i pokazuje podgląd z opłatą. Transakcja jest podpisywana lokalnie, potem wysyłana do mempool.space (BTC) albo publicnode.com (ETH/BSC).
- Testnet: Bitcoin Testnet4, Ethereum Sepolia, BSC Testnet. Darmowe monety zdobędziesz w „faucetach”.

## Dla programisty

- Front: czysty HTML, CSS i JS (`js/`). Serwer: Node bez zależności (`server/`: `index.js`, `auth.js`, `store.js`, `binance.js`).
- Biblioteka kryptograficzna portfela to `js/vendor/wallet-lib.js`, zbudowana z `wallet-build/` (@scure/bip39, @scure/bip32, @scure/btc-signer, ethers). Przebudowa:
  ```bash
  cd wallet-build && npm ci && npm run build
  ```
- Przy każdej zmianie podnieś wersję w `APP_VERSION` (`js/core.js`) i `VERSION` (`sw.js`) oraz dopisz wpis do `CHANGELOG`.
- Binance można przekierować na atrapę zmiennymi `BINANCE_BASE` i `BINANCE_TESTNET_BASE` (do testów).
