#!/bin/bash
# Instalacja Bzika na serwerze Ubuntu/Debian jako osobnej usługi obok planera i Formularzy.
# Użycie (na serwerze):  sudo bash quizy/deploy/install.sh bzik.twojadomena.pl [port]
# Ponowne uruchomienie aktualizuje program. Konta i quizy w /var/lib/bzik zostają.
set -euo pipefail

DOMAIN="${1:-}"
APP=/opt/bzik/app
UNIT=/etc/systemd/system/bzik.service
OLD_PORT="$(sed -n 's/^Environment=PORT=//p' "$UNIT" 2>/dev/null || true)"
PORT="${2:-${OLD_PORT:-3100}}" # aktualizacja bez podanego portu zostawia dotychczasowy
[[ "$DOMAIN" =~ ^([a-z0-9-]+\.)+[a-z]{2,}$ ]] || { echo "Podaj domenę, np.: sudo bash quizy/deploy/install.sh bzik.twojadomena.pl"; exit 1; }
[[ "$PORT" =~ ^[1-9][0-9]{3,4}$ ]] && [ "$PORT" -ge 1024 ] && [ "$PORT" -le 65535 ] || { echo "Port to liczba od 1024 do 65535, np. 3100."; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Uruchom przez sudo."; exit 1; }
SRC="$(cd "$(dirname "$0")/.." && pwd)"

for tool in curl ss; do
  command -v $tool >/dev/null || { apt-get -o DPkg::Lock::Timeout=900 update -q; apt-get -o DPkg::Lock::Timeout=900 install -y -q curl ca-certificates iproute2; break; }
done

# Port może zajmować tylko działający już Bzik.
if [ -n "$(ss -Hltn "sport = :$PORT")" ] && ! { [ "$OLD_PORT" = "$PORT" ] && systemctl is-active --quiet bzik; }; then
  echo "Port $PORT jest zajęty przez inny program. Podaj inny, np.: sudo bash quizy/deploy/install.sh $DOMAIN $((PORT + 1))"
  exit 1
fi

BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
install -d -m 755 /opt/bzik

echo "== Node.js"
good_node() { [ -x "$1/node" ] && [ -x "$1/npm" ] && [ "$("$1/node" -p 'process.versions.node.split(".")[0]')" -ge 20 ]; }
BIN=""
for dir in /usr/bin /opt/bzik/node/bin; do
  if good_node "$dir"; then BIN="$dir"; break; fi
done
if [ -z "$BIN" ]; then
  # Własna kopia tylko dla Bzika: Node używany przez boty planera zostaje bez zmian.
  case "$(uname -m)" in x86_64) ARCH=x64 ;; aarch64) ARCH=arm64 ;; *) echo "Nieobsługiwany procesor: $(uname -m)"; exit 1 ;; esac
  URL=https://nodejs.org/dist/latest-v22.x
  curl -fsSL "$URL/SHASUMS256.txt" -o "$BUILD/sumy"
  LINE="$(grep -E "  node-v[0-9.]+-linux-$ARCH\.tar\.gz$" "$BUILD/sumy")"
  FILE="${LINE##* }"
  curl -fsSL "$URL/$FILE" -o "$BUILD/$FILE"
  (cd "$BUILD" && echo "$LINE" | sha256sum -c --quiet)
  mkdir "$BUILD/node"
  tar -xzf "$BUILD/$FILE" -C "$BUILD/node" --strip-components=1 --no-same-owner
  rm -rf /opt/bzik/node
  mv "$BUILD/node" /opt/bzik/node
  chmod 755 /opt/bzik/node
  BIN=/opt/bzik/node/bin
fi
echo "   $("$BIN/node" -v) z $BIN"

echo "== Program"
rm -rf "$APP.new"
install -d -m 755 "$APP.new"
cp -r "$SRC/server" "$SRC/public" "$SRC/package.json" "$SRC/package-lock.json" "$APP.new/"
(cd "$APP.new" && PATH="$BIN:$PATH" npm ci --omit=dev --ignore-scripts --no-audit --no-fund --no-update-notifier --cache "$BUILD/npm" --loglevel=error)
chown -R root:root "$APP.new"
chmod -R u=rwX,go=rX "$APP.new"

echo "== Usługa systemd"
id bzik >/dev/null 2>&1 || useradd --system --home-dir /var/lib/bzik --shell /usr/sbin/nologin bzik
cat > "$BUILD/bzik.service" <<UNITFILE
[Unit]
Description=Bzik - quizy na żywo
After=network.target

[Service]
User=bzik
StateDirectory=bzik
StateDirectoryMode=0700
UMask=0077
WorkingDirectory=/var/lib/bzik
Environment=NODE_ENV=production
Environment=HOST=127.0.0.1
Environment=PORT=$PORT
Environment=DATA_FILE=/var/lib/bzik/bzik.json
ExecStart=$BIN/node --max-old-space-size=256 $APP/server/index.js
Restart=always
RestartSec=5
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
MemoryMax=512M
TasksMax=128
LogRateLimitIntervalSec=30s
LogRateLimitBurst=300
SyslogIdentifier=bzik

[Install]
WantedBy=multi-user.target
UNITFILE

# Podmiana na końcu. Poprzednia wersja czeka obok, na wypadek gdyby nowa nie ruszyła.
rm -rf "$APP.old" "$UNIT.old"
if [ -d "$APP" ]; then mv "$APP" "$APP.old"; fi
if [ -f "$UNIT" ]; then cp "$UNIT" "$UNIT.old"; fi
mv "$APP.new" "$APP"
install -m 644 "$BUILD/bzik.service" "$UNIT"
systemctl daemon-reload
systemctl enable bzik >/dev/null 2>&1
systemctl restart bzik || true

for _ in $(seq 20); do
  if systemctl is-active --quiet bzik && curl -fs "http://127.0.0.1:$PORT/api/start" >/dev/null; then
    rm -rf "$APP.old" "$UNIT.old"
    echo
    echo "Bzik działa na porcie $PORT."
    echo "Teraz w planerze, w zakładce Strony, dodaj domenę $DOMAIN jako „Aplikacja na porcie” z portem $PORT."
    echo "Jeśli ta strona już tam jest, nic więcej nie trzeba robić."
    exit 0
  fi
  sleep 1
done

echo "Nowa wersja nie wystartowała. Ostatnie logi:"
journalctl -u bzik -n 20 --no-pager || true
if [ -d "$APP.old" ] && [ -f "$UNIT.old" ]; then
  rm -rf "$APP"
  mv "$APP.old" "$APP"
  mv "$UNIT.old" "$UNIT"
  systemctl daemon-reload
  systemctl restart bzik && echo "Przywróciłem poprzednią wersję."
fi
exit 1
