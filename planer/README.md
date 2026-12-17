# Planer – darmowy planer filmów na YouTube i TikToka

Własna wersja narzędzi typu repurpose.io. Działa na Twoim komputerze i nie ma abonamentu.
Dostęp jest tylko na hasło i tylko z tego komputera.

## Uruchomienie

**Windows:** zainstaluj Pythona 3.10+ z python.org (zaznacz „Add to PATH”) i kliknij dwa razy `start.bat`.
**Mac/Linux:** `./start.sh`

Otworzy się http://localhost:5000. Przy pierwszym wejściu ustawiasz hasło, a potem w zakładce
**Połączenia** podłączasz YouTube i TikToka (instrukcja jest na stronie).

## Jak to działa

1. Wrzucasz film, wpisujesz tytuł, opis i hasztagi, wybierasz platformy i godzinę.
2. **YouTube:** film jest wysyłany od razu jako prywatny z datą publikacji, a YouTube sam
   go upubliczni o tej godzinie. Komputer może być wtedy wyłączony.
3. **TikTok:** API TikToka nie ma planowania, więc planer wysyła film dokładnie o tej godzinie.
   **Komputer z włączonym planerem musi wtedy działać.** Jeśli był wyłączony, film pójdzie
   zaraz po ponownym uruchomieniu.
4. Gdy wysyłka się nie uda, planer próbuje 3 razy co 5 minut. Potem pokazuje błąd i przycisk „Ponów”.

## Ograniczenia platform (to nie wina planera)

- **YouTube:** projekt Google bez zatwierdzenia („audit”) może mieć filmy z API zablokowane
  jako prywatne. Wniosek jest darmowy: formularz „YouTube API Services – Audit and Quota Extension”.
  Limit API to około 6 filmów dziennie.
- **TikTok:** aplikacja bez audytu publikuje tylko prywatnie (SELF_ONLY). Po audycie
  w developers.tiktok.com publikuje publicznie.

## Bezpieczeństwo

- Planer nasłuchuje tylko na `127.0.0.1`, więc z innych urządzeń nie da się wejść.
  Jeśli chcesz wchodzić np. z telefonu w tej samej sieci: `PLANER_HOST=0.0.0.0`
  (na własne ryzyko; hasło dalej obowiązuje).
- Klucze aplikacji wpisujesz w pliku `.env` obok `start.bat` (planer sam go tworzy). Tokeny i filmy leżą na Windowsie w `Dokumenty\Planer\data` (na Linuksie/serwerze w `planer/data/` lub `PLANER_DATA`). Nie wrzucaj tego folderu nigdzie. Planer zawsze uruchamiaj z rozpakowanego folderu, nie prosto z ZIP-a.
- `PLANER_DRYRUN=1` włącza tryb testowy, w którym nic nie jest naprawdę wysyłane.

## Łącznik z Claude (zakładka „Łącznik”)

**1. Kolejka na GitHubie** – Claude w chmurze wrzuca filmy i plik `kolejka/kolejka.json` do Twojego repo,
a planer co 10 minut go sprawdza i sam planuje nowe wpisy.
- Zaznacz „Sprawdzaj kolejkę automatycznie” i kliknij „Zapisz” (repo i gałąź są już wpisane).
- „Sprawdź teraz” pobiera kolejkę od razu.
- Każdy wpis (`id`) importuje się raz. Wpisy z minionym terminem są pomijane.
- Format wpisu: `{"id", "file", "title", "description", "publish_at": "2026-12-19T18:00", "platforms": [...]}`.
  Bez `platforms` film idzie na wszystkie podłączone konta.

**2. Wtyczka MCP dla Claude na Twoim komputerze** (Claude Desktop / Claude Code)
- Kliknij „Włącz API i wygeneruj klucz” i skopiuj gotową konfigurację do `claude_desktop_config.json`.
- Claude dostaje narzędzia: `planer_status`, `planer_list`, `planer_schedule`, `planer_sync`.
- Plik wtyczki: `claude_mcp.py` (bez dodatkowych bibliotek).

API (dla własnych skryptów), nagłówek `Authorization: Bearer <klucz>`:
`GET /api/status`, `GET /api/posts`, `POST /api/posts` (multipart: `video`, `title`, `description`, `publish_at`, `platforms`), `POST /api/posts/<id>/video` (podmiana filmu w zaplanowanym poście: `video`, opcjonalnie `title`, `description`), `POST /api/sync`.

## Boty (hosting, tylko administrator)

Zakładka **Boty** w panelu: wgrywasz kod bota (`.zip`, `.py` albo `.js`), ustawiasz polecenie startowe
(np. `python main.py`, `node index.js`) i zmienne środowiskowe (np. `TOKEN=…`). Serwer instaluje zależności
(`requirements.txt` / `package.json`), uruchamia bota 24/7, podnosi go po awarii i pokazuje logi na żywo.
Boty działają w usłudze `planer-boty` jako osobny użytkownik `planerbot`, bez dostępu do danych planera
(`/opt/planer/data`), z limitem pamięci 1,5 GB. Logi nadzorcy: `journalctl -u planer-boty -f`.
