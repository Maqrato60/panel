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

## Na serwerze (nginx)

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
