# KryptoPortfel

Aplikacja webowa do śledzenia inwestycji w kryptowaluty. Działa w całości w przeglądarce: nie potrzebuje backendu, kompilacji ani klucza API.

## Funkcje

- **Portfel**: wartość, zainwestowana kwota, niezrealizowany i zrealizowany zysk/strata (metoda średniego kosztu), zmiana 24h, wykres alokacji.
- **Rynek**: top 100 kryptowalut z CoinGecko (cena, 24h, 7d, kapitalizacja, mini-wykres 7 dni), wyszukiwarka, lista obserwowanych ★.
- **Szczegóły monety**: interaktywny wykres ceny (24h / 7d / 30d / 1 rok) i statystyki.
- **Transakcje**: kupno i sprzedaż z ceną, prowizją, datą i notatką. Nie da się sprzedać więcej, niż się posiada.
- **Alerty cenowe**: powyżej lub poniżej progu, z powiadomieniem w przeglądarce.
- Przełącznik waluty **USD / PLN** (kurs na żywo).
- **Eksport / import** danych do JSON (kopia zapasowa).
- **Tryb demo**: gdy CoinGecko jest niedostępne, aplikacja pokazuje dane przykładowe.

Dane portfela zapisują się w `localStorage` tej przeglądarki.

## Uruchomienie

Lokalnie (dowolny serwer statyczny):

```bash
cd crypto-app
python3 -m http.server 8080
# otwórz http://localhost:8080
```

W Dockerze:

```bash
docker build -t kryptoportfel crypto-app
docker run -p 8080:80 kryptoportfel
```

## Uwagi

- Wewnętrznie wszystkie kwoty są trzymane w USD. Transakcje wpisane w PLN są przeliczane po bieżącym kursie USD/PLN, bez historycznego kursu z dnia transakcji.
- Darmowe API CoinGecko ma limit zapytań. Ceny odświeżają się co 60 s.
- Aplikacja służy do śledzenia portfela i nie jest poradą inwestycyjną.
