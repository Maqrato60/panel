# Planer na serwerze

Potrzebujesz:
- serwera VPS z Ubuntu 22.04/24.04 lub Debianem 12 (wystarczy najtańszy, 1 GB RAM),
- domeny albo subdomeny (np. `planer.twojadomena.pl`) z rekordem **A** ustawionym na IP serwera,
- otwartych portów **80 i 443** (Caddy sam pobierze certyfikat HTTPS).

## Instalacja

1. Na swoim komputerze skopiuj folder `planer` na serwer. Jeśli chcesz zachować hasło
   i połączenia z YouTube/TikTokiem, skopiuj go razem z folderem `data`:
   ```
   scp -r planer root@IP_SERWERA:/root/
   ```
2. Na serwerze:
   ```
   cd /root/planer
   sudo bash deploy/install.sh planer.twojadomena.pl
   ```
3. Otwórz `https://planer.twojadomena.pl` i zaloguj się (albo ustaw hasło, jeśli to świeża instalacja).

Aktualizacja: skopiuj nowy folder `planer` i uruchom `install.sh` jeszcze raz. Dane w `/opt/planer/data` zostają.

## Po przeniesieniu na serwer

- **YouTube:** w Google Cloud Console → Credentials → Twój OAuth client dopisz w „Authorized redirect URIs”
  `https://planer.twojadomena.pl/oauth/youtube/callback`. W planerze w „Połączenia” zmień Redirect URI
  na ten sam adres i zapisz. Istniejące połączenie działa dalej, nowy adres jest potrzebny przy ponownym łączeniu.
- **TikTok:** bez zmian.
- **Claude w chmurze:** zakładka „Łącznik” → punkt 2.

## Przydatne komendy

```
journalctl -u planer -f        # logi na żywo
systemctl restart planer       # restart
```
Kopia zapasowa: folder `/opt/planer/data` (baza, klucze, filmy).
