#!/bin/bash
# Instalacja Formularzy na serwerze Ubuntu/Debian jako osobnej usługi obok planera.
# Użycie (na serwerze, w folderze formularze):  sudo bash deploy/install.sh formularze.twojadomena.pl [port]
# Ponowne uruchomienie aktualizuje program i nie wymaga już podawania domeny. Dane w /var/lib/formularze zostają.
# Później wystarczy polecenie:  sudo formularze-aktualizuj
set -euo pipefail

UNIT=/etc/systemd/system/formularze.service
saved() { [ -f "$UNIT" ] && sed -n "s|^Environment=$1=||p" "$UNIT" | head -1 || true; }
DOMAIN="${1:-$(saved ADRES | sed 's|^https://||')}"
PORT="${2:-$(saved PORT)}"
PORT="${PORT:-8080}"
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
install -m 755 "$SRC/deploy/aktualizuj.sh" /usr/local/bin/formularze-aktualizuj.new
mv /usr/local/bin/formularze-aktualizuj.new /usr/local/bin/formularze-aktualizuj
JAR=/opt/formularze/formularze.jar
rm -f "$JAR.poprzedni" "$UNIT.poprzedni"
[ ! -f "$JAR" ] || cp -p "$JAR" "$JAR.poprzedni"
install -m 644 "$BUILD/formularze.jar" /opt/formularze/formularze.jar.new
mv /opt/formularze/formularze.jar.new /opt/formularze/formularze.jar
# Ustawienia usługi też wracają przy cofnięciu, bo ta aktualizacja mogła zmienić port albo domenę.
[ ! -f "$UNIT" ] || cp -p "$UNIT" "$UNIT.poprzedni"
cat > "$UNIT" <<UNIT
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

starts() {
  systemctl restart formularze || return 1
  for _ in $(seq 20); do
    sleep 1
    systemctl is-active --quiet formularze && curl -fs "http://127.0.0.1:$PORT/api/me" >/dev/null && return 0
  done
  return 1
}

if starts; then
  rm -f "$UNIT.poprzedni"
  echo
  echo "Formularze w wersji $(cat "$SRC/src/main/resources/wersja.txt") działają na porcie $PORT."
  echo "Następna aktualizacja: sudo formularze-aktualizuj"
  if [ ! -f "$JAR.poprzedni" ]; then
    echo "Teraz w planerze, w zakładce Strony, dodaj domenę $DOMAIN jako „Aplikacja na porcie” z portem $PORT."
    echo "Klucz do panelu organizatora pokaże: sudo cat /var/lib/formularze/klucz.txt"
  fi
  exit 0
fi
echo "Nowa wersja nie wystartowała. Zobacz: journalctl -u formularze -n 50"
if [ -f "$JAR.poprzedni" ]; then
  mv "$JAR.poprzedni" "$JAR"
  if [ -f "$UNIT.poprzedni" ]; then
    mv "$UNIT.poprzedni" "$UNIT"
    systemctl daemon-reload
    PORT="$(saved PORT)"
  fi
  if starts; then echo "Przywrócono poprzednią wersję i działa."; else echo "Poprzednia wersja też nie wystartowała."; fi
fi
exit 1
