#!/usr/bin/env sh
# Uruchamia KryptoPortfel lokalnie: http://localhost:8080
cd "$(dirname "$0")" || exit 1
URL="http://localhost:8080"
( sleep 1; (xdg-open "$URL" || open "$URL") >/dev/null 2>&1 ) &
if command -v node >/dev/null 2>&1; then
  exec node serve.js 8080
else
  echo "Brak Node.js – używam Pythona. Otwórz $URL"
  exec python3 -m http.server 8080 --bind 127.0.0.1
fi
