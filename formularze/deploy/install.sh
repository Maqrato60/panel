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
INSTALLING=""
finish() {
  local code=$?
  set +e
  # Błąd albo zerwane połączenie w połowie instalacji: wraca poprzednia wersja razem z danymi. Terminala może już nie być.
  if [ -n "$INSTALLING" ]; then
    rollback
    systemctl restart formularze
    echo "Instalacja przerwana. Przywrócono poprzednią wersję."
  fi
  rm -rf "$BUILD"
  exit "$code"
}
trap finish EXIT
trap 'exit 1' INT TERM HUP
bash "$SRC/deploy/zbuduj.sh" "$BUILD/formularze.jar"

echo "== Usługa systemd"
id formularze >/dev/null 2>&1 || useradd --system --home-dir /var/lib/formularze --shell /usr/sbin/nologin formularze
install -d -m 755 /opt/formularze
install -m 755 "$SRC/deploy/aktualizuj.sh" /usr/local/bin/formularze-aktualizuj.new
mv /usr/local/bin/formularze-aktualizuj.new /usr/local/bin/formularze-aktualizuj
cat > /usr/local/bin/formularze-odzyskaj <<'ODZYSKAJ'
#!/bin/bash
# Tworzy klucz do odzyskania dostępu do panelu. Działa raz, przez godzinę.
[ "$(id -u)" = 0 ] || { echo "Uruchom przez sudo."; exit 1; }
cd /
exec runuser -u formularze -- env DANE=/var/lib/formularze java -jar /opt/formularze/formularze.jar --odzyskaj
ODZYSKAJ
chmod 755 /usr/local/bin/formularze-odzyskaj

# Klucz szyfrujący leży poza folderem z danymi i czyta go tylko root. Usłudze przekazuje go systemd.
DATA=/var/lib/formularze
KEY=/etc/formularze/sejf.klucz
CREDENTIAL=""
if [ "$(systemctl --version | sed -n '1s/^systemd \([0-9]*\).*/\1/p')" -ge 247 ]; then
  install -d -m 700 /etc/formularze
  if [ ! -s "$KEY" ]; then
    if [ -s "$DATA/sejf.klucz" ]; then
      install -m 600 "$DATA/sejf.klucz" "$KEY.tmp"
    elif [ ! -e "$DATA/sejf.txt" ]; then
      (umask 077; od -An -tx1 -N32 /dev/urandom | tr -d ' \n' > "$KEY.tmp")
    fi
    # Klucz musi być na pewno na dysku, zanim program zaszyfruje nim dane.
    if [ -s "$KEY.tmp" ]; then
      sync "$KEY.tmp"
      mv "$KEY.tmp" "$KEY"
      sync /etc/formularze
    fi
  fi
  if [ -s "$KEY" ]; then CREDENTIAL="LoadCredential=sejf.klucz:$KEY"; fi
fi

healthy() { systemctl is-active --quiet formularze && curl -fs --max-time 5 "http://127.0.0.1:$1/api/me" >/dev/null; }

starts() {
  systemctl restart formularze || return 1
  for _ in $(seq 20); do
    sleep 1
    if healthy "$PORT"; then return 0; fi
  done
  return 1
}

# Folder $DATA.przed istnieje tylko od rozpoczęcia instalacji do jej udanego końca. Nowa wersja może zmienić format danych,
# więc do poprzedniej wracają też dane, z którymi działała. Te z nieudanej próby skrypt odkłada i nigdy sam nie kasuje.
set_aside() {
  local kept="$DATA.nieudana-$(date +%Y%m%d-%H%M%S)"
  mv "$1" "$kept"
  echo "Dane z przerwanej instalacji są w $kept. Usuń ten folder, gdy sprawdzisz, że nic nie brakuje." || true
}

rollback() {
  trap '' INT TERM HUP
  touch "$DATA.cofanie"
  systemctl stop formularze || true
  if [ -f "$JAR.poprzedni" ]; then mv "$JAR.poprzedni" "$JAR"; fi
  if [ -f "$UNIT.poprzedni" ]; then
    mv "$UNIT.poprzedni" "$UNIT"
    systemctl daemon-reload
  fi
  if [ -d "$DATA.przed" ]; then
    if [ -d "$DATA" ]; then set_aside "$DATA"; fi
    mv "$DATA.przed" "$DATA"
  fi
  rm -f "$DATA.cofanie"
  INSTALLING=""
  trap 'exit 1' INT TERM HUP
}

JAR=/opt/formularze/formularze.jar
if [ -f "$DATA.cofanie" ]; then
  echo "Kończę przerwane przywracanie poprzedniej wersji."
  rollback
elif [ -d "$DATA.przed" ]; then
  if healthy "$(saved PORT)"; then
    set_aside "$DATA.przed"
  else
    echo "Poprzednia aktualizacja została przerwana. Najpierw przywracam stan sprzed niej."
    rollback
  fi
fi
rm -rf "$DATA.przed.tmp"
HAD_OLD=""
if [ -f "$JAR" ] && [ -f "$UNIT" ]; then HAD_OLD=1; fi
INSTALLING=1
rm -f "$JAR.poprzedni" "$UNIT.poprzedni"
if [ -n "$HAD_OLD" ]; then
  cp -p "$JAR" "$JAR.poprzedni"
  # Ustawienia usługi też wracają przy cofnięciu, bo ta aktualizacja mogła zmienić port albo domenę.
  cp -p "$UNIT" "$UNIT.poprzedni"
fi
if [ -d "$DATA" ]; then
  systemctl stop formularze 2>/dev/null || true
  cp -a "$DATA" "$DATA.przed.tmp" || { rm -rf "$DATA.przed.tmp"; echo "Za mało miejsca na kopię danych."; exit 1; }
  mv "$DATA.przed.tmp" "$DATA.przed"
fi
install -m 644 "$BUILD/formularze.jar" "$JAR.new"
mv "$JAR.new" "$JAR"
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
$CREDENTIAL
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
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
RestrictNamespaces=yes
RestrictSUIDSGID=yes
RestrictRealtime=yes
LockPersonality=yes
CapabilityBoundingSet=
SystemCallArchitectures=native
MemoryMax=512M
TasksMax=128
SyslogIdentifier=formularze

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable formularze >/dev/null

if starts; then
  # Zmiana nazwy jest natychmiastowa, więc nawet przerwane kasowanie nie zostawi czegoś, co wygląda jak niedokończona instalacja.
  rm -rf "$DATA.kosz"
  if [ -d "$DATA.przed" ]; then mv "$DATA.przed" "$DATA.kosz"; fi
  INSTALLING=""
  rm -rf "$DATA.kosz" "$JAR.poprzedni" "$UNIT.poprzedni"
  if [ -n "$CREDENTIAL" ] && cmp -s "$KEY" "$DATA/sejf.klucz"; then rm -f "$DATA/sejf.klucz"; fi
  echo
  echo "Formularze w wersji $(cat "$SRC/src/main/resources/wersja.txt") działają na porcie $PORT."
  echo "Następna aktualizacja: sudo formularze-aktualizuj"
  if [ -z "$HAD_OLD" ]; then
    echo "Teraz w planerze, w zakładce Strony, dodaj domenę $DOMAIN jako „Aplikacja na porcie” z portem $PORT."
  fi
  if [ -f "$DATA/klucz.txt" ] && [ ! -f "$DATA/konto.json" ]; then
    echo "Otwórz https://$DOMAIN i załóż konto. Klucz do tego pokaże: sudo cat $DATA/klucz.txt"
  fi
  exit 0
fi
echo "Nowa wersja nie wystartowała. Zobacz: journalctl -u formularze -n 50"
rollback
if [ -n "$HAD_OLD" ]; then
  PORT="$(saved PORT)"
  if starts; then echo "Przywrócono poprzednią wersję i działa."; else echo "Poprzednia wersja też nie wystartowała."; fi
fi
exit 1
