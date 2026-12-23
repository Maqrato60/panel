#!/bin/bash
# Buduje formularze.jar samym JDK (17+), bez Mavena i bez pobierania czegokolwiek.
# Użycie: bash deploy/zbuduj.sh [plik-wynikowy.jar]
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$SRC/formularze.jar}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
javac --release 17 -encoding UTF-8 -d "$TMP" "$SRC"/src/main/java/pl/formularze/*.java
cp -r "$SRC/src/main/resources/." "$TMP/"
jar --create --file "$OUT" --main-class pl.formularze.App -C "$TMP" .
