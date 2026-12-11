#!/bin/bash
# Uruchamiany WEWNĄTRZ budowanego systemu (chroot) przez build.sh.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
SRC=/tmp/mietekos
VERSION="$(cat "$SRC/VERSION")"
APT_OPTS=(-y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold)

echo "[chroot] Blokuję snapy (MietekOS używa zwykłych pakietów .deb i Flatpaka)"
cat > /etc/apt/preferences.d/no-snap.pref <<'EOF'
Package: snapd
Pin: release a=*
Pin-Priority: -10
EOF

# Pakiety w Ubuntu, które są tylko "przejściówkami" do snapów — nie chcemy ich.
cat > /etc/apt/preferences.d/no-snap-transitional.pref <<'EOF'
Package: firefox thunderbird chromium-browser
Pin: release o=Ubuntu
Pin-Priority: -10
EOF

# Nie uruchamiaj usług w trakcie budowania.
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod +x /usr/sbin/policy-rc.d

apt-get update
apt-get "${APT_OPTS[@]}" install ca-certificates curl gnupg locales tzdata debconf-utils

echo "[chroot] Język polski, strefa czasowa, klawiatura"
sed -i 's/^# *pl_PL.UTF-8/pl_PL.UTF-8/; s/^# *en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen 2>/dev/null || true
grep -q '^pl_PL.UTF-8' /etc/locale.gen 2>/dev/null || echo 'pl_PL.UTF-8 UTF-8' >> /etc/locale.gen
locale-gen pl_PL.UTF-8 en_US.UTF-8
update-locale LANG=pl_PL.UTF-8 LANGUAGE=pl:en
ln -sf /usr/share/zoneinfo/Europe/Warsaw /etc/localtime
echo Europe/Warsaw > /etc/timezone
cat > /etc/default/keyboard <<'EOF'
XKBMODEL="pc105"
XKBLAYOUT="pl"
XKBVARIANT=""
XKBOPTIONS=""
BACKSPACE="guess"
EOF
debconf-set-selections <<'EOF'
keyboard-configuration keyboard-configuration/layoutcode string pl
keyboard-configuration keyboard-configuration/xkb-keymap select pl
lightdm shared/default-x-display-manager select lightdm
EOF

echo "[chroot] Instaluję pakiety z packages.txt"
mapfile -t PKGS < <(sed 's/#.*//' "$SRC/packages.txt" | tr -s ' \t' '\n' | grep -v '^$')
apt-get "${APT_OPTS[@]}" install "${PKGS[@]}"
apt-get "${APT_OPTS[@]}" purge snapd 2>/dev/null || true

echo "[chroot] Przeglądarka internetowa"
BROWSER_DESKTOP=""
if [ "${SKIP_FIREFOX:-0}" != "1" ] && \
   curl -fsSL --max-time 30 https://packages.mozilla.org/apt/repo-signing-key.gpg -o /tmp/mozilla.gpg; then
  install -d -m 0755 /etc/apt/keyrings
  gpg --dearmor < /tmp/mozilla.gpg > /etc/apt/keyrings/packages.mozilla.org.gpg
  echo "deb [signed-by=/etc/apt/keyrings/packages.mozilla.org.gpg] https://packages.mozilla.org/apt mozilla main" \
    > /etc/apt/sources.list.d/mozilla.list
  cat > /etc/apt/preferences.d/mozilla.pref <<'EOF'
Package: *
Pin: origin packages.mozilla.org
Pin-Priority: 1000
EOF
  apt-get update
  apt-get "${APT_OPTS[@]}" install firefox firefox-l10n-pl
  BROWSER_DESKTOP=firefox.desktop
else
  echo "[chroot] Repozytorium Mozilli niedostępne — instaluję przeglądarkę GNOME Web (Epiphany)"
  apt-get "${APT_OPTS[@]}" install epiphany-browser
  BROWSER_DESKTOP=org.gnome.Epiphany.desktop
fi

echo "[chroot] Edytor kodu: Visual Studio Code"
if [ "${SKIP_VSCODE:-0}" != "1" ] && \
   curl -fsSL --max-time 30 https://packages.microsoft.com/keys/microsoft.asc -o /tmp/microsoft.asc; then
  install -d -m 0755 /etc/apt/keyrings
  gpg --dearmor < /tmp/microsoft.asc > /etc/apt/keyrings/packages.microsoft.gpg
  echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/packages.microsoft.gpg] https://packages.microsoft.com/repos/code stable main" \
    > /etc/apt/sources.list.d/vscode.list
  apt-get update
  apt-get "${APT_OPTS[@]}" install code || echo "[chroot] VS Code niedostępny — zostaje Geany"
else
  echo "[chroot] Repozytorium Microsoftu niedostępne — edytorem kodu jest Geany"
fi

echo "[chroot] Flatpak + Flathub (tysiące dodatkowych aplikacji w Sklepie)"
flatpak remote-add --if-not-exists --system flathub https://dl.flathub.org/repo/flathub.flatpakrepo || \
  echo "[chroot] (Flathub zostanie dodany przy pierwszym uruchomieniu)"

echo "[chroot] Nakładka plików MietekOS"
cp -a "$SRC/rootfs/." /
install -D -m 0644 "$SRC/art/wallpaper.png" /usr/share/backgrounds/mietekos/mietekos.png
install -D -m 0644 "$SRC/art/login.png" /usr/share/backgrounds/mietekos/login.png
chmod 0755 /usr/local/sbin/mietekos-* 2>/dev/null || true
install -D -m 0644 "$SRC/art/logo.png" /usr/share/pixmaps/mietekos.png
install -m 0644 "$SRC/art/logo.png" /etc/skel/.face
install -D -m 0644 "$SRC/art/logo.png" /usr/share/icons/hicolor/256x256/apps/mietekos.png
install -D -m 0644 "$SRC/art/claude.png" /usr/share/icons/hicolor/256x256/apps/mietekos-claude.png
install -D -m 0644 "$SRC/art/logo.png" /etc/calamares/branding/mietekos/logo.png
install -D -m 0644 "$SRC/art/wallpaper.png" /etc/calamares/branding/mietekos/welcome.png
chmod 0755 /usr/local/bin/mietekos-* 2>/dev/null || true
gtk-update-icon-cache -f /usr/share/icons/hicolor 2>/dev/null || true

echo "[chroot] Skróty klawiszowe jak w Windowsie"
python3 - <<'PYEOF'
import xml.etree.ElementTree as ET
path = "/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-keyboard-shortcuts.xml"
tree = ET.parse(path)
root = tree.getroot()

def section(parent, name):
    for p in parent.findall("property"):
        if p.get("name") == name:
            return p
    return ET.SubElement(parent, "property", name=name, type="empty")

def put(sec, key, value):
    for p in list(sec):
        if p.get("name") == key:
            sec.remove(p)
    ET.SubElement(sec, "property", name=key, type="string", value=value)

commands = section(section(root, "commands"), "default")
for key, cmd in {
    "Super_L": "xfce4-popup-whiskermenu",
    "<Super>e": "thunar",
    "<Super>l": "xflock4",
    "<Super>r": "xfce4-appfinder --collapsed",
    "<Super>i": "xfce4-settings-manager",
    "<Super>c": "mietekos-claude",
    "<Super>p": "mietekos-projekty",
    "<Super>t": "xfce4-terminal",
    "<Super>d": "xfdesktop --windowlist",
    "<Primary><Shift>Escape": "xfce4-taskmanager",
    "<Primary><Alt>Delete": "xfce4-taskmanager",
    "<Primary><Alt>t": "xfce4-terminal",
    "Print": "xfce4-screenshooter -f",
    "<Shift><Super>s": "xfce4-screenshooter -r",
    "<Alt>Print": "xfce4-screenshooter -w",
}.items():
    put(commands, key, cmd)

xfwm = section(section(root, "xfwm4"), "default")
for key, action in {
    "<Super>Left": "tile_left_key",
    "<Super>Right": "tile_right_key",
    "<Super>Up": "maximize_window_key",
    "<Super>Down": "hide_window_key",
    "<Super>Tab": "cycle_windows_key",
    "<Alt>F4": "close_window_key",
}.items():
    put(xfwm, key, action)
tree.write(path, encoding="UTF-8", xml_declaration=True)
PYEOF

echo "[chroot] Ekran startowy z logo MietekOS"
if [ -d /usr/share/plymouth/themes/spinner ]; then
  install -m 0644 "$SRC/art/plymouth.png" /usr/share/plymouth/themes/spinner/watermark.png
  sed -i 's/^WatermarkVerticalAlignment=.*/WatermarkVerticalAlignment=.45/'     /usr/share/plymouth/themes/spinner/spinner.plymouth 2>/dev/null || true
  update-alternatives --install /usr/share/plymouth/themes/default.plymouth default.plymouth     /usr/share/plymouth/themes/spinner/spinner.plymouth 200
  update-alternatives --set default.plymouth /usr/share/plymouth/themes/spinner/spinner.plymouth
fi

echo "[chroot] Zapora sieciowa (włączona)"
sed -i "s/^ENABLED=.*/ENABLED=yes/" /etc/ufw/ufw.conf 2>/dev/null || true

echo "[chroot] Automatyczne aktualizacje zabezpieczeń"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'APTEOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
APT::Periodic::AutocleanInterval "7";
APTEOF
sed -i "s/@VERSION@/$VERSION/g" /etc/calamares/branding/mietekos/branding.desc

# Domyślna tapeta XFCE -> tapeta MietekOS (działa dla każdego monitora).
for f in /usr/share/backgrounds/xfce/xfce-shapes.svg /usr/share/backgrounds/xfce/xfce-blue.jpg \
         /usr/share/backgrounds/xfce/xfce-verticals.png; do
  [ -e "$f" ] || continue
  dpkg-divert --local --rename --add "$f"
  ln -sf /usr/share/backgrounds/mietekos/mietekos.png "$f"
done

# Domyślna przeglądarka w panelu (ikona obok menu).
if [ -f "/usr/share/applications/$BROWSER_DESKTOP" ]; then
  install -d /etc/skel/.config/xfce4/panel/launcher-10
  cp "/usr/share/applications/$BROWSER_DESKTOP" /etc/skel/.config/xfce4/panel/launcher-10/browser.desktop
fi
cat > /etc/xdg/mimeapps.list <<EOF
[Default Applications]
x-scheme-handler/http=$BROWSER_DESKTOP
x-scheme-handler/https=$BROWSER_DESKTOP
text/html=$BROWSER_DESKTOP
application/pdf=org.gnome.Evince.desktop
EOF
cat > /etc/xdg/xfce4/helpers.rc <<'EOF'
WebBrowser=custom-WebBrowser
TerminalEmulator=xfce4-terminal
FileManager=thunar
EOF
install -d /usr/share/xfce4/helpers
cat > /usr/share/xfce4/helpers/custom-WebBrowser.desktop <<EOF
[Desktop Entry]
NoDisplay=true
Version=1.0
Encoding=UTF-8
Type=X-XFCE-Helper
X-XFCE-Category=WebBrowser
X-XFCE-CommandsWithParameter=xdg-open "%s"
Icon=web-browser
Name=Domyślna przeglądarka
X-XFCE-Commands=gtk-launch $BROWSER_DESKTOP
EOF

echo "[chroot] Tożsamość systemu: MietekOS $VERSION"
rm -f /etc/os-release /usr/lib/os-release
cat > /usr/lib/os-release <<EOF
PRETTY_NAME="MietekOS $VERSION"
NAME="MietekOS"
VERSION_ID="$VERSION"
VERSION="$VERSION (Mietek)"
VERSION_CODENAME=noble
ID=mietekos
ID_LIKE="ubuntu debian"
HOME_URL="https://github.com/maqrato60/panel"
SUPPORT_URL="https://github.com/maqrato60/panel/issues"
BUG_REPORT_URL="https://github.com/maqrato60/panel/issues"
UBUNTU_CODENAME=noble
LOGO=mietekos
EOF
ln -sf ../usr/lib/os-release /etc/os-release
cat > /etc/lsb-release <<EOF
DISTRIB_ID=MietekOS
DISTRIB_RELEASE=$VERSION
DISTRIB_CODENAME=noble
DISTRIB_DESCRIPTION="MietekOS $VERSION"
EOF
echo "MietekOS $VERSION \\n \\l" > /etc/issue
echo "MietekOS $VERSION" > /etc/issue.net
echo mietekos > /etc/hostname
cat > /etc/hosts <<'EOF'
127.0.0.1 localhost
127.0.1.1 mietekos
::1 localhost ip6-localhost ip6-loopback
EOF
# Bez reklam Ubuntu w terminalu.
chmod -x /etc/update-motd.d/* 2>/dev/null || true

echo "[chroot] Ustawienia GRUB-a po instalacji na dysk"
sed -i 's/^GRUB_DISTRIBUTOR=.*/GRUB_DISTRIBUTOR="MietekOS"/' /etc/default/grub 2>/dev/null || true
grep -q '^GRUB_DISTRIBUTOR=' /etc/default/grub 2>/dev/null || echo 'GRUB_DISTRIBUTOR="MietekOS"' >> /etc/default/grub

echo "[chroot] Usługi"
systemctl enable NetworkManager lightdm tlp cups bluetooth 2>/dev/null || true
systemctl set-default graphical.target
systemctl disable systemd-networkd-wait-online.service 2>/dev/null || true

echo "[chroot] initramfs (z obsługą uruchamiania z pendrive)"
rm -f /usr/sbin/policy-rc.d
update-initramfs -u -k all

echo "[chroot] Sprzątanie"
apt-get -y autoremove --purge
apt-get clean
rm -rf /var/lib/apt/lists/* /var/cache/apt/*.bin /tmp/*.gpg /tmp/*.asc /root/.cache /var/log/*.log
: > /etc/machine-id
rm -f /var/lib/dbus/machine-id
find /var/log -type f -exec truncate -s 0 {} +
echo "[chroot] Gotowe"
