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

Żadna nie zawiera sekretu.

| Zmienna | Na serwerze | Domyślnie | Znaczenie |
|---|---|---|---|
| `HOST` | `127.0.0.1` | wszystkie adresy | Z tą wartością program jest dostępny tylko przez Caddy |
| `PORT` | `8080` | `8080` | Port programu |
| `DANE` | `/var/lib/formularze` | `dane` | Folder z danymi, program musi móc w nim pisać |
| `ADRES` | `https://formularze.twojadomena.pl` | pusta | Publiczny adres bez ukośnika na końcu. Włącza ciasteczko tylko dla HTTPS i liczenie limitów według adresu gościa z `X-Forwarded-For`. Ustawiaj ją tylko za Caddy lub innym serwerem HTTPS |
| `SEJF` | nieustawiona | pusta | Ścieżka do pliku z kluczem szyfrującym, jeśli ma leżeć poza `DANE`. Na serwerze robi to `LoadCredential` w usłudze systemd |

Sekrety są w plikach, nigdy w repozytorium ani w logach:

- `/etc/formularze/sejf.klucz`: klucz szyfrujący dane. Tworzy go `install.sh`, a czyta tylko root i usługa. **Bez niego kopii danych nie da się odczytać**, więc zapisz go też poza serwerem (zakładka Bezpieczeństwo, „Zapisz klucz”). Przy systemd starszym niż 247 leży w `DANE/sejf.klucz`.
- `DANE/klucz.txt`: jednorazowy klucz do założenia konta. Znika po użyciu.

## Instalacja obok planera

1. Ustaw domenę lub subdomenę (np. z duckdns.org) na IP serwera.
2. Na serwerze wklej te dwa polecenia, ze swoją domeną w drugim:
   ```
   curl -fsSLo aktualizuj.sh https://raw.githubusercontent.com/Maqrato60/panel/claude/confident-bardeen-w7qaxx/formularze/deploy/aktualizuj.sh
   sudo bash aktualizuj.sh formularze.twojadomena.pl
   ```
   Skrypt sam pobierze folder `formularze` z GitHuba. Możesz też skopiować ten folder ręcznie i uruchomić w nim `sudo bash deploy/install.sh formularze.twojadomena.pl`.
   Gdy port 8080 jest zajęty, dopisz inny na końcu, np. `... formularze.twojadomena.pl 8085`.
   Skrypt instaluje Javę 17 (jeśli jej brakuje), buduje program i zakłada usługę `formularze` z osobnym użytkownikiem. Nie zmienia planera ani konfiguracji Caddy.
3. W planerze otwórz zakładkę **Strony** i dodaj tę samą domenę jako **Aplikacja na porcie** z portem `8080`. Caddy sam pobierze certyfikat HTTPS.
4. Odczytaj klucz poleceniem `sudo cat /var/lib/formularze/klucz.txt`, otwórz domenę, wpisz go i załóż konto: login i hasło. Potem włącz kody z aplikacji w zakładce Bezpieczeństwo. Formularz Among Us będzie już na liście.

## Aktualizacja

```
sudo formularze-aktualizuj
```

Polecenie pobiera najnowszą wersję, buduje ją i uruchamia. Domena, port i dane zostają. Strona jest przez chwilę wyłączona, bo skrypt robi kopię danych. Gdy nowa wersja nie wystartuje, wraca poprzednia razem z danymi, a dane z nieudanej próby zostają w `/var/lib/formularze.nieudana-<data>`.
Jeśli instalacja powstała przed wersją 8, tego polecenia jeszcze nie ma. Wtedy raz wykonaj punkt 2 z instalacji.

Przy pierwszym starcie nowej wersji program sam robi kopię formularzy i odpowiedzi w `DANE/kopie` (zostaje 5 ostatnich). Numer wersji widać na dole listy formularzy.

**Aktualizacja do wersji 9.** Klucz z `klucz.txt` przestaje otwierać panel. Przy pierwszym wejściu strona poprosi o założenie konta: jeśli byłeś zalogowany w tej przeglądarce, od razu, a w innej po wpisaniu klucza. Formularze, odpowiedzi i linki dla graczy działają bez zmian.

## Nie mogę się zalogować

```
sudo formularze-odzyskaj
```

Polecenie wypisze klucz ważny godzinę. Na stronie logowania wybierz „Nie mogę się zalogować”, wpisz go i ustaw nowe hasło.

## Dane i kopia zapasowa

W folderze `DANE`:

- `formularze/<id>.json`: pytania i ustawienia,
- `odpowiedzi/<id>.jsonl`: odpowiedzi, po jednej w wierszu,
- `konto.json`: konto organizatora, zalogowane urządzenia i dziennik,
- `klucz.txt`: klucz do założenia konta lub odzyskania dostępu, tylko do czasu użycia,
- `sejf.txt`: znacznik do sprawdzania, czy klucz szyfrujący pasuje,
- `uszkodzone/`: kopie plików, w których znalazły się nieczytelne wpisy,
- `kopie/`: kopie zrobione przed aktualizacjami,
- `wersja.txt`: wersja programu, która ostatnio używała tych danych,
- `blokada`: pilnuje, żeby na tych samych danych działał tylko jeden program.

Pliki są zaszyfrowane. Pełna kopia zapasowa to ten folder i klucz `/etc/formularze/sejf.klucz`, najlepiej trzymane osobno. Czytelną wersję zapisze `sudo env DANE=/var/lib/formularze SEJF=/etc/formularze/sejf.klucz java -jar /opt/formularze/formularze.jar --odszyfruj /root/dane-jawne`.

Przywrócenie danych z takiego folderu albo ze zwykłej kopii `/var/lib/formularze` (obecne trafią najpierw do `kopie/`):

```
sudo systemctl stop formularze
sudo env DANE=/var/lib/formularze SEJF=/etc/formularze/sejf.klucz java -jar /opt/formularze/formularze.jar --przywroc /root/dane-jawne
sudo systemctl start formularze
``` Jeden formularz przyjmuje do 10 000 odpowiedzi i około 20 MB danych.

## Przydatne polecenia

```
systemctl status formularze
journalctl -u formularze -f
systemctl restart formularze
```
