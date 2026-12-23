#!/bin/bash
# Instalacja planera na serwerze Ubuntu/Debian z automatycznym HTTPS (Caddy).
# Użycie (na serwerze, w rozpakowanym folderze planer):  sudo bash deploy/install.sh planer.twojadomena.pl
# Można uruchomić ponownie, żeby zaktualizować planer - dane w /opt/planer/data zostają.
set -euo pipefail

DOMAIN="${1:-}"
if [ -z "$DOMAIN" ]; then echo "Podaj domenę, np.: sudo bash deploy/install.sh planer.twojadomena.pl"; exit 1; fi
if [ "$(id -u)" != 0 ]; then echo "Uruchom przez sudo."; exit 1; fi
SRC="$(cd "$(dirname "$0")/.." && pwd)"
[ -f "$SRC/app.py" ] || { echo "Nie widzę app.py w $SRC"; exit 1; }

echo "== Pakiety"
echo "   (jeśli system akurat się aktualizuje, czekam aż skończy - do 15 min)"
apt-get -o DPkg::Lock::Timeout=900 update -q
apt-get -o DPkg::Lock::Timeout=900 install -y -q python3 python3-venv rsync curl gpg ffmpeg
if ! command -v caddy >/dev/null; then
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor --yes -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
  apt-get -o DPkg::Lock::Timeout=900 update -q && apt-get -o DPkg::Lock::Timeout=900 install -y -q caddy
fi

echo "== Pliki planera"
id planer >/dev/null 2>&1 || useradd --system --home-dir /opt/planer --shell /usr/sbin/nologin planer
mkdir -p /opt/planer/app /opt/planer/data
rsync -a --delete --exclude .venv --exclude data --exclude boty --exclude strony --exclude __pycache__ --exclude .env "$SRC/" /opt/planer/app/
# jeśli obok leży folder data z komputera (hasło, klucze, połączenia) - przenieś go przy pierwszej instalacji
if [ -d "$SRC/data" ] && [ ! -f /opt/planer/data/planer.db ]; then
  echo "   przenoszę dane z $SRC/data"; rsync -a "$SRC/data/" /opt/planer/data/
fi
python3 -m venv /opt/planer/venv
/opt/planer/venv/bin/pip install -q --upgrade pip
/opt/planer/venv/bin/pip install -q -r /opt/planer/app/requirements.txt
echo "== AI (model językowy na procesorze + predyktor wyświetleń)"
/opt/planer/venv/bin/pip install -q onnxruntime "tokenizers<1" numpy || echo "   (AI: onnxruntime się nie zainstalował)"
if ! /opt/planer/venv/bin/python -c "import llama_cpp" 2>/dev/null; then
  /opt/planer/venv/bin/pip install -q --prefer-binary llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu \
    || { apt-get -o DPkg::Lock::Timeout=900 install -y -q build-essential cmake && /opt/planer/venv/bin/pip install -q llama-cpp-python; } \
    || echo "   (AI: llama-cpp-python się nie zainstalował - scenariusze AI nie zadziałają)"
fi
chown -R planer:planer /opt/planer/app /opt/planer/venv /opt/planer/data
chown planer:planer /opt/planer
chmod 755 /opt/planer
chmod 700 /opt/planer/data

echo "== Hosting botów (osobny użytkownik bez dostępu do danych planera)"
id planerbot >/dev/null 2>&1 || useradd --system --home-dir /opt/planer/boty --shell /usr/sbin/nologin planerbot
usermod -aG planerbot planer
mkdir -p /opt/planer/boty
chown planerbot:planerbot /opt/planer/boty
chmod 2770 /opt/planer/boty
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)" -lt 18 ]; then
  echo "   instaluję Node.js 20 (dla botów w JavaScripcie)"
  curl -fsSL https://deb.nodesource.com/setup_20.x | bash - >/dev/null && apt-get -o DPkg::Lock::Timeout=900 install -y -q nodejs || echo "   (Node.js się nie zainstalował - boty w Pythonie działają dalej)"
fi

echo "== Usługa systemd"
cat > /etc/systemd/system/planer.service <<UNIT
[Unit]
Description=Planer filmów
After=network-online.target
Wants=network-online.target

[Service]
User=planer
WorkingDirectory=/opt/planer/app
Environment=PLANER_DATA=/opt/planer/data
Environment=PLANER_HOST=127.0.0.1
Environment=PLANER_PORT=5000
Environment=PLANER_PUBLIC_URL=https://$DOMAIN
ExecStart=/opt/planer/venv/bin/python app.py
Restart=always
RestartSec=5
# zapas na otwarte pliki/połączenia i limit logów - żeby błąd w pętli nie zapchał dysku
LimitNOFILE=65536
LogRateLimitIntervalSec=30s
LogRateLimitBurst=300
SyslogIdentifier=planer

[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/planer-discord.service <<UNIT
[Unit]
Description=Planer - bot Discord
After=network-online.target planer.service
Wants=network-online.target

[Service]
User=planer
WorkingDirectory=/opt/planer/app
Environment=PLANER_DATA=/opt/planer/data
Environment=PLANER_PUBLIC_URL=https://$DOMAIN
ExecStart=/opt/planer/venv/bin/python discord_bot.py
Restart=always
RestartSec=15
LogRateLimitIntervalSec=30s
LogRateLimitBurst=300
SyslogIdentifier=planer

[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/planer-boty.service <<UNIT
[Unit]
Description=Planer - hosting botów
After=network-online.target
Wants=network-online.target

[Service]
User=planerbot
Group=planerbot
UMask=0007
WorkingDirectory=/opt/planer/boty
Environment=PLANER_BOTS=/opt/planer/boty
ExecStart=/opt/planer/venv/bin/python /opt/planer/app/boty.py
Restart=always
RestartSec=5
# boty nie mogą ruszać systemu ani danych planera, a ich zużycie jest ograniczone
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=/opt/planer/boty
InaccessiblePaths=/opt/planer/data
MemoryMax=1500M
TasksMax=512
LogRateLimitIntervalSec=30s
LogRateLimitBurst=300
SyslogIdentifier=planer-boty

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable planer planer-discord planer-boty >/dev/null
systemctl restart planer planer-discord planer-boty

echo "== Limity logów"
mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=500M\n' > /etc/systemd/journald.conf.d/planer.conf
systemctl restart systemd-journald || true
# logi planera trzymamy tylko w journalu (z limitem 500 MB), nie dublujemy w /var/log/syslog
if [ -d /etc/rsyslog.d ]; then
  echo ':programname, isequal, "planer" stop' > /etc/rsyslog.d/10-planer.conf
  systemctl restart rsyslog 2>/dev/null || true
fi

echo "== Hosting stron (zakładka Strony)"
mkdir -p /opt/planer/strony/oczekujace /etc/caddy/strony /var/lib/planer-strony /usr/local/lib/planer
chown -R planer:planer /opt/planer/strony
chmod 755 /opt/planer/strony /var/lib/planer-strony
install -o root -g root -m 755 "$SRC/deploy/przeladuj_strony.py" /usr/local/lib/planer/przeladuj_strony.py
touch /opt/planer/strony/.przeladuj && chown planer:planer /opt/planer/strony/.przeladuj
cat > /etc/systemd/system/planer-strony.path <<UNIT
[Unit]
Description=Planer - zmiany w hostowanych stronach

[Path]
PathModified=/opt/planer/strony/.przeladuj
Unit=planer-strony.service

[Install]
WantedBy=multi-user.target
UNIT
cat > /etc/systemd/system/planer-strony.service <<UNIT
[Unit]
Description=Planer - sprawdzenie i przeładowanie stron w Caddy

[Service]
Type=oneshot
ExecStart=/usr/bin/python3 /usr/local/lib/planer/przeladuj_strony.py
UNIT
systemctl daemon-reload
systemctl enable --now planer-strony.path >/dev/null

echo "== HTTPS (Caddy)"
# admin Caddy tylko przez gniazdo dostępne dla użytkownika caddy (boty i inne programy nie przestawią konfiguracji)
cat > /etc/caddy/Caddyfile <<CADDY
{
	admin unix//var/lib/caddy/admin.sock
}

$DOMAIN {
	request_body {
		max_size 4GB
	}
	reverse_proxy 127.0.0.1:5000 {
		transport http {
			read_timeout 10m
			write_timeout 10m
		}
	}
}

# strony dodane w zakładce Strony (sprawdzone przez przeladuj_strony.py)
import /etc/caddy/strony/*.caddy
CADDY
systemctl reload caddy || systemctl restart caddy
systemctl start planer-strony.service || true

sleep 2
if systemctl is-active --quiet planer; then
  echo
  echo "Gotowe: https://$DOMAIN"
  echo "Logi:   journalctl -u planer -f"
else
  echo "Planer nie wystartował - zobacz: journalctl -u planer -n 50"; exit 1
fi
