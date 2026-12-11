#!/usr/bin/env bash
# MietekOS — skrypt budujący obraz ISO (Live USB) na bazie Ubuntu 24.04 LTS.
#
# Uruchom jako root na Ubuntu 24.04 (albo w kontenerze: zob. README.md):
#   sudo ./build.sh
#
# Zmienne (opcjonalne):
#   MIRROR=http://archive.ubuntu.com/ubuntu   serwer z pakietami
#   WORK=./work                                katalog roboczy
#   OUT=./out                                  gdzie zapisać ISO
#   COMPRESSION=xz                             xz (mniejszy plik) lub zstd (szybciej)
#   SKIP_FIREFOX=1                             nie próbuj instalować Firefoksa z repo Mozilli
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SUITE=noble
ARCH=amd64
MIRROR="${MIRROR:-http://archive.ubuntu.com/ubuntu}"
WORK="${WORK:-$HERE/work}"
OUT="${OUT:-$HERE/out}"
COMPRESSION="${COMPRESSION:-xz}"
VERSION="$(cat "$HERE/VERSION")"
ROOT="$WORK/chroot"
ISO="$WORK/iso"
ISO_NAME="MietekOS-${VERSION}-amd64.iso"

log() { printf '\n\033[1;35m[MietekOS]\033[0m %s\n' "$*"; }

[ "$(id -u)" -eq 0 ] || { echo "Uruchom jako root (sudo ./build.sh)"; exit 1; }

for tool in debootstrap mksquashfs xorriso grub-mkrescue mformat rsvg-convert; do
  command -v "$tool" >/dev/null || {
    echo "Brakuje narzędzia: $tool"
    echo "Zainstaluj: apt-get install debootstrap squashfs-tools xorriso grub-pc-bin grub-efi-amd64-bin mtools dosfstools librsvg2-bin"
    exit 1
  }
done

umount_all() {
  for m in dev/pts dev proc sys run; do
    mountpoint -q "$ROOT/$m" 2>/dev/null && umount -lf "$ROOT/$m" || true
  done
}
trap umount_all EXIT

# --- 1. System bazowy -------------------------------------------------------
if [ ! -f "$ROOT/.debootstrap-done" ]; then
  log "1/6 Pobieram system bazowy (debootstrap $SUITE)…"
  rm -rf "$ROOT"
  mkdir -p "$ROOT"
  debootstrap --arch="$ARCH" --variant=minbase --components=main,restricted,universe,multiverse \
    "$SUITE" "$ROOT" "$MIRROR"
  touch "$ROOT/.debootstrap-done"
else
  log "1/6 System bazowy już jest — pomijam debootstrap"
fi

# --- 2. Grafika (tapeta itp.) -----------------------------------------------
log "2/6 Generuję grafiki"
mkdir -p "$WORK/art"
rsvg-convert -w 1920 -h 1080 "$HERE/branding/wallpaper.svg" -o "$WORK/art/wallpaper.png"
rsvg-convert -w 640 -h 480 "$HERE/branding/grub.svg" -o "$WORK/art/grub.png"
rsvg-convert -w 256 -h 256 "$HERE/branding/logo.svg" -o "$WORK/art/logo.png"
rsvg-convert -w 256 -h 256 "$HERE/branding/claude.svg" -o "$WORK/art/claude.png"
rsvg-convert -w 300 -h 300 "$HERE/branding/logo.svg" -o "$WORK/art/plymouth.png"
rsvg-convert -w 1920 -h 1080 "$HERE/branding/login.svg" -o "$WORK/art/login.png"

# --- 3. Konfiguracja wewnątrz systemu (chroot) ------------------------------
log "3/6 Instaluję pakiety i konfiguruję MietekOS (to potrwa)…"
mount --bind /dev "$ROOT/dev"
mount --bind /dev/pts "$ROOT/dev/pts"
mount -t proc proc "$ROOT/proc"
mount -t sysfs sys "$ROOT/sys"
mount -t tmpfs tmpfs "$ROOT/run"

cat > "$ROOT/etc/apt/sources.list" <<EOF
deb $MIRROR $SUITE main restricted universe multiverse
deb $MIRROR $SUITE-updates main restricted universe multiverse
deb $MIRROR $SUITE-security main restricted universe multiverse
EOF
rm -f "$ROOT/etc/resolv.conf"
cp -L /etc/resolv.conf "$ROOT/etc/resolv.conf" 2>/dev/null || echo "nameserver 1.1.1.1" > "$ROOT/etc/resolv.conf"

rm -rf "$ROOT/tmp/mietekos"
mkdir -p "$ROOT/tmp/mietekos"
cp "$HERE/packages.txt" "$HERE/chroot-setup.sh" "$ROOT/tmp/mietekos/"
cp -a "$HERE/rootfs" "$ROOT/tmp/mietekos/rootfs"
cp -a "$WORK/art" "$ROOT/tmp/mietekos/art"
echo "$VERSION" > "$ROOT/tmp/mietekos/VERSION"

chroot "$ROOT" /usr/bin/env -i \
  HOME=/root PATH=/usr/sbin:/usr/bin:/sbin:/bin LANG=C.UTF-8 \
  DEBIAN_FRONTEND=noninteractive SKIP_FIREFOX="${SKIP_FIREFOX:-0}" \
  /bin/bash /tmp/mietekos/chroot-setup.sh

rm -rf "$ROOT/tmp/mietekos"
rm -f "$ROOT/etc/resolv.conf"
ln -s ../run/systemd/resolve/stub-resolv.conf "$ROOT/etc/resolv.conf"
umount_all

# --- 4. Struktura ISO --------------------------------------------------------
log "4/6 Przygotowuję strukturę płyty"
rm -rf "$ISO"
mkdir -p "$ISO/casper" "$ISO/boot/grub" "$ISO/.disk"

KERNEL="$(ls -1 "$ROOT"/boot/vmlinuz-* | sort -V | tail -1)"
INITRD="$(ls -1 "$ROOT"/boot/initrd.img-* | sort -V | tail -1)"
cp "$KERNEL" "$ISO/casper/vmlinuz"
cp "$INITRD" "$ISO/casper/initrd"

chroot "$ROOT" dpkg-query -W --showformat='${Package} ${Version}\n' > "$ISO/casper/filesystem.manifest"
echo "MietekOS $VERSION \"Mietek\" - amd64 ($(date -u +%Y%m%d))" > "$ISO/.disk/info"
touch "$ISO/.disk/casper-uuid-generic"

cp "$HERE/grub/grub.cfg" "$ISO/boot/grub/grub.cfg"
cp "$WORK/art/grub.png" "$ISO/boot/grub/background.png"
sed -i "s/@VERSION@/$VERSION/g" "$ISO/boot/grub/grub.cfg"

# --- 5. SquashFS -------------------------------------------------------------
log "5/6 Kompresuję system plików ($COMPRESSION)…"
if [ "$COMPRESSION" = "zstd" ]; then
  COMP_OPTS=(-comp zstd -Xcompression-level 19)
else
  COMP_OPTS=(-comp xz -Xbcj x86)
fi
mksquashfs "$ROOT" "$ISO/casper/filesystem.squashfs" -noappend -b 1M "${COMP_OPTS[@]}" \
  -e boot/grub -e .debootstrap-done
du -sx --block-size=1 "$ROOT" | cut -f1 > "$ISO/casper/filesystem.size"

# --- 6. Obraz ISO (BIOS + UEFI, hybrydowy — działa z pendrive) --------------
log "6/6 Składam obraz ISO"
mkdir -p "$OUT"
grub-mkrescue -o "$OUT/$ISO_NAME" "$ISO" \
  --compress=xz \
  -- -volid "MIETEKOS" 2>&1 | grep -v "^xorriso : UPDATE" || true
[ -s "$OUT/$ISO_NAME" ] || { echo "Nie udało się zbudować ISO"; exit 1; }
(cd "$OUT" && sha256sum "$ISO_NAME" > "$ISO_NAME.sha256")

log "Gotowe! $OUT/$ISO_NAME ($(du -h "$OUT/$ISO_NAME" | cut -f1))"
