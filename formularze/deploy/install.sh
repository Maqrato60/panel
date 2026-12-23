#!/bin/bash
# Instalacja Formularzy na serwerze Ubuntu/Debian jako osobnej usługi obok planera.
# Użycie (na serwerze, w folderze formularze):  sudo bash deploy/install.sh formularze.twojadomena.pl [port]
# Ponowne uruchomienie aktualizuje program. Dane w /var/lib/formularze zostają.
set -euo pipefail

DOMAIN="${1:-}"
PORT="${2:-8080}"
[[ "$DOMAIN" =~ ^([a-z0-9-]+\.)+[a-z]{2,}$ ]] || { echo "Podaj domenę, np.: sudo bash deploy/install.sh formularze.twojadomena.pl"; exit 1; }
[[ "$PORT" =~ ^[0-9]{4,5}$ ]] || { echo "Port to liczba, np. 8080."; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Uruchom przez sudo."; exit 1; }
SRC="$(cd "$(dirname "$0")/.." && pwd)"

echo "== Java"
if ! command -v javac >/dev/null || [ "$(javac -version 2>/dev/null | grep -oE '[0-9]+' | head -1)" -lt 17 ]; then
  apt-get -o DPkg::Lock::Timeout=900 update -q
  apt-get -o DPkg::Lock::Timeout=900 install -y -q openjdk-17-jdk-headless
fi

echo "== Budowanie"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
bash "$SRC/deploy/zbuduj.sh" "$BUILD/formularze.jar"

echo "== Usługa systemd"
id formularze >/dev/null 2>&1 || useradd --system --home-dir /var/lib/formularze --shell /usr/sbin/nologin formularze
install -d -m 755 /opt/formularze
install -m 644 "$BUILD/formularze.jar" /opt/formularze/formularze.jar.new
mv /opt/formularze/formularze.jar.new /opt/formularze/formularze.jar
cat > /etc/systemd/system/formularze.service <<UNIT
[Unit]
Description=Formularze
After=network.target

[Service]
User=formularze
StateDirectory=formularze
StateDirectoryMode=0700
UMask=0077
WorkingDirectory=/var/lib/formularze
Environment=HOST=127.0.0.1
Environment=PORT=$PORT
Environment=DANE=/var/lib/formularze
Environment=ADRES=https://$DOMAIN
ExecStart=$(command -v java) -Xmx256m -jar /opt/formularze/formularze.jar --bez-przegladarki
SuccessExitStatus=143
Restart=always
RestartSec=5
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
MemoryMax=512M
TasksMax=128
SyslogIdentifier=formularze

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable formularze >/dev/null
systemctl restart formularze

for _ in $(seq 20); do
  if curl -fs "http://127.0.0.1:$PORT/api/me" >/dev/null; then
    echo
    echo "Formularze działają na porcie $PORT."
    echo "Teraz w planerze, w zakładce Strony, dodaj domenę $DOMAIN jako „Aplikacja na porcie” z portem $PORT."
    echo "Klucz do panelu organizatora pokaże: sudo cat /var/lib/formularze/klucz.txt"
    exit 0
  fi
  sleep 1
done
echo "Program nie wystartował. Zobacz: journalctl -u formularze -n 50"
exit 1
