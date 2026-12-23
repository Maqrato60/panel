# Hosting Formularzy

**To nie jest strona statyczna.** Potrzebny jest serwer, bo to on zapisuje formularze i odpowiedzi oraz pilnuje, żeby czytał je tylko organizator. Nie wgrywaj folderu `web` jako „Pliki strony”: strona się otworzy, ale nic nie zapisze.

## W skrócie

| | |
|---|---|
| Język | Java 17 lub nowsza, bez bibliotek i bez bazy danych |
| Budowanie | `bash deploy/zbuduj.sh` (samo JDK) albo `mvn package` (razem z testami, plik `target/formularze.jar`) |
| Polecenie startowe | `java -Xmx256m -jar formularze.jar --bez-przegladarki` |
| Port | `8080`, zmienisz go przez `PORT` |
| Dane | folder z `DANE`, na serwerze `/var/lib/formularze` |
| Sprawdzenie, czy działa | `GET /api/me` zwraca kod 200 |

Wyniki liczy moduł C++ skompilowany do WebAssembly. Gotowy `silnik.wasm` jest w repozytorium, więc serwer nie potrzebuje kompilatora C++.

## Zmienne środowiskowe

Żadna nie jest sekretem.

| Zmienna | Na serwerze | Domyślnie | Znaczenie |
|---|---|---|---|
| `HOST` | `127.0.0.1` | wszystkie adresy | Z tą wartością program jest dostępny tylko przez Caddy |
| `PORT` | `8080` | `8080` | Port programu |
| `DANE` | `/var/lib/formularze` | `dane` | Folder z danymi, program musi móc w nim pisać |
| `ADRES` | `https://formularze.twojadomena.pl` | pusta | Publiczny adres bez ukośnika na końcu. Włącza ciasteczko tylko dla HTTPS i liczenie limitów według adresu gościa z `X-Forwarded-For`. Ustawiaj ją tylko za Caddy lub innym serwerem HTTPS |

Jedyny sekret to klucz organizatora. Program tworzy go przy pierwszym starcie w `DANE/klucz.txt` i nie wypisuje go do logów, gdy `ADRES` jest ustawiony.

## Instalacja obok planera

1. Ustaw domenę lub subdomenę (np. z duckdns.org) na IP serwera.
2. Skopiuj folder `formularze` na serwer i uruchom w nim:
   ```
   sudo bash deploy/install.sh formularze.twojadomena.pl
   ```
   Gdy port 8080 jest zajęty, dopisz inny na końcu, np. `... formularze.twojadomena.pl 8085`.
   Skrypt instaluje Javę 17 (jeśli jej brakuje), buduje program i zakłada usługę `formularze` z osobnym użytkownikiem. Nie zmienia planera ani konfiguracji Caddy.
3. W planerze otwórz zakładkę **Strony** i dodaj tę samą domenę jako **Aplikacja na porcie** z portem `8080`. Caddy sam pobierze certyfikat HTTPS.
4. Odczytaj klucz poleceniem `sudo cat /var/lib/formularze/klucz.txt`, otwórz domenę i wpisz go. Formularz Among Us będzie już na liście.

Aktualizacja: skopiuj nowy folder i uruchom `install.sh` jeszcze raz. Dane zostają.

## Dane i kopia zapasowa

W folderze `DANE`:

- `formularze/<id>.json`: pytania i ustawienia,
- `odpowiedzi/<id>.jsonl`: odpowiedzi, po jednej w wierszu,
- `klucz.txt`: klucz organizatora. Aby go zmienić, usuń plik i uruchom usługę ponownie.
- `blokada`: pilnuje, żeby na tych samych danych działał tylko jeden program.

Kopia tego folderu to pełna kopia zapasowa. Jeden formularz przyjmuje do 10 000 odpowiedzi i około 20 MB danych.

## Przydatne polecenia

```
systemctl status formularze
journalctl -u formularze -f
systemctl restart formularze
```
