# KryptoPortfel 2.0

Aplikacja do śledzenia kryptowalut, którą instalujesz na swoim komputerze lub telefonie (PWA). Działa lokalnie i offline, a wszystkie dane trzyma na Twoim urządzeniu.

## Funkcje

| Zakładka | Co robi |
|---|---|
| **Portfel** | Łączna wartość (transakcje + adresy), zysk/strata, zmiana 24h, wykres wartości w czasie, alokacja |
| **Rynek** | Top 100 kryptowalut na żywo, kapitalizacja rynku, dominacja BTC, kurs USD/PLN, liderzy wzrostów i spadków, obserwowane ★, wykresy 24h/7d/30d/1r |
| **Handel** | Konto demo: kupno i sprzedaż wirtualnymi pieniędzmi po prawdziwych cenach. Zlecenia rynkowe i z limitem, prowizja 0,1%, pozycje, historia |
| **Portfele** | Twoje adresy BTC, ETH, BNB (BSC), SOL, LTC, DOGE: saldo prosto z blockchaina, kod QR do odbioru, link do eksploratora |
| **Transakcje** | Ręczny zapis prawdziwych zakupów i sprzedaży (średnia cena zakupu, zysk) |
| **Alerty** | Powiadomienie, gdy cena przebije próg |
| **Ustawienia** | Instalacja, aktualizacje, kopia zapasowa (eksport/import), reset konta demo, historia zmian |

**Po każdym wejściu** aplikacja pokazuje okno „Co nowego”: zmianę wartości portfela i konta demo od ostatniej wizyty, ruchy cen Twoich monet, zrealizowane zlecenia, alerty i sytuację na rynku. Gdy wyjdzie nowa wersja, pojawia się pasek „Zaktualizuj teraz”.

**Wszystko się zapisuje** w pamięci przeglądarki na tym urządzeniu: transakcje, adresy, konto demo, alerty, obserwowane, ostatnia zakładka i ostatnie kursy. Dzięki temu aplikacja startuje od razu, także bez internetu.

## Uruchomienie i instalacja (jak aplikacja na pulpicie)

1. Uruchom lokalny serwer:
   - **Windows:** dwuklik `start.bat`
   - **macOS / Linux:** `./start.sh`
   - albo ręcznie: `node serve.js` (lub `python3 -m http.server 8080`)
2. Otwórz **http://localhost:8080** w Chrome lub Edge.
3. Kliknij **„⬇ Zainstaluj”** (w aplikacji albo ikonę w pasku adresu).

Po instalacji KryptoPortfel ma własne okno i ikonę w menu Start lub w Docku. Działa też offline, nawet bez uruchomionego serwera. Dane są przypisane do adresu `http://localhost:8080`, więc zawsze używaj tego samego portu.

**Na telefonie** instalacja wymaga adresu HTTPS, więc aplikację trzeba opublikować, np. na GitHub Pages albo przez Docker za HTTPS. Potem w Chrome wybierz „Zainstaluj”, a w Safari Udostępnij → „Do ekranu początkowego”.

Docker:

```bash
docker build -t kryptoportfel crypto-app
docker run -p 8080:80 kryptoportfel
```

## Bezpieczeństwo

- Zakładka **Portfele** przechowuje wyłącznie **adresy publiczne**, tylko do podglądu salda i odbioru środków. Aplikacja nie generuje kluczy prywatnych i nie wysyła kryptowalut. Do tego używaj Exodusa lub portfela sprzętowego.
- Jeśli wkleisz frazę seed albo klucz prywatny, aplikacja ostrzeże Cię i nie zapisze go.
- **Handel** odbywa się na koncie demo (wirtualne pieniądze). Prawdziwe kupno wymaga konta na giełdzie.
- Nie ma żadnego serwera z Twoimi danymi. Do zewnętrznych serwisów trafiają tylko zapytania o kursy (CoinGecko) i o salda Twoich adresów (mempool.space, publicnode.com, litecoinspace.org, blockchair.com).

## Dla programisty

- Czysty HTML, CSS i JS, bez kompilacji. Kod jest w `js/`: `core.js` (stan, API, formatowanie), `portfolio.js`, `trade.js`, `wallets.js`, `main.js`.
- Kod QR: biblioteka `qrcode-generator` (MIT), w `js/vendor/`.
- Przy każdej zmianie plików podnieś wersję w **dwóch miejscach**: `APP_VERSION` w `js/core.js` i `VERSION` w `sw.js`. Dopisz też wpis do `CHANGELOG`. Użytkownicy zobaczą wtedy pasek aktualizacji i listę zmian.
- Transakcje w PLN są przeliczane po bieżącym kursie USD/PLN, bez kursu historycznego.
