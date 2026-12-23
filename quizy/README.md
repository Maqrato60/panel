# Bzik – quizy na żywo

Prowadzący otwiera pokój na dużym ekranie, a gracze dołączają z telefonów kodem lub przez QR, bez konta.

## Tryby

| Tryb | Zasady |
| --- | --- |
| Klasyk | Wspólne pytanie, punkty za szybkość i serię |
| Skarbiec | Dobra odpowiedź otwiera skrzynię: złoto, mnożnik, strata, kradzież albo zamiana |
| Wyścig | Dobra odpowiedź daje wybór: pewny krok, ryzykowny skok lub psota. Meta po 30 polach |
| Fabryka | Dobra odpowiedź to maszyna, ulepszenie albo gotówka. Maszyny zarabiają same |
| Przetrwanie | Trzy serca, coraz mniej czasu, wygrywa ostatni żywy |
| Stawka | Po zobaczeniu pytania obstawiasz 10%, 50% albo 100% punktów, potem odpowiadasz |
| Łowisko | Dobra odpowiedź to połów: płytko, głęboko albo w otchłani |
| Wieża | Każde piętro zwiększa chwiejność. Zawalona wieża spada do ostatniej podpory |
| Boss | Wszyscy razem przeciw potworowi, na czas |
| Lina | Dwie drużyny, liczy się przewaga siły na osobę |

## Uruchomienie

Potrzebny jest Node.js 20 lub nowszy.

```bash
npm ci
```

```bash
npm start
```

Strona działa na porcie 3100. Zmienne: `PORT`, `HOST`, `DATA_FILE` (domyślnie `data/bzik.json`: konta i quizy, warto robić kopię).
Trwające gry są w pamięci, więc restart serwera je kończy.

## Na serwerze obok planera

1. Ustaw nową subdomenę (np. z duckdns.org) na IP serwera.
2. Pobierz program na serwer i zainstaluj go. Zamień `bzik.duckdns.org` na swoją domenę:

```bash
mkdir -p ~/bzik && curl -fsSL https://github.com/Maqrato60/panel/archive/refs/heads/claude/peaceful-ramanujan-b1yhv1.tar.gz | tar -xz -C ~/bzik --strip-components=1 --wildcards '*/quizy/*'
```

```bash
sudo bash ~/bzik/quizy/deploy/install.sh bzik.duckdns.org
```

3. W planerze, w zakładce **Strony**, dodaj tę domenę jako **Aplikacja na porcie** z portem `3100`. Caddy sam pobierze certyfikat HTTPS.

Aktualizacja to te same dwa polecenia. Konta i quizy zostają, ale trwające gry się kończą. Jeśli nowa wersja nie ruszy, wraca poprzednia.
Gdy port 3100 jest zajęty, dopisz inny na końcu drugiego polecenia. Skrypt nie zmienia planera, Formularzy ani Caddy.

| | |
| --- | --- |
| Program | `/opt/bzik` |
| Konta i quizy | `/var/lib/bzik/bzik.json` (kopia tego pliku to pełna kopia zapasowa) |
| Logi | `journalctl -u bzik -f` |
| Restart | `sudo systemctl restart bzik` |

## Na serwerze z nginx

Proxy musi przepuszczać WebSocket i przekazywać oryginalny `Host`. Aplikację najlepiej wystawić tylko lokalnie: `HOST=127.0.0.1`.

```nginx
location / {
    proxy_pass http://127.0.0.1:3100;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $http_host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

## Testy

```bash
npm test
```
