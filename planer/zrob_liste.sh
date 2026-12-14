#!/bin/sh
# Generuje pliki.txt (lista plików planera + SHA-256) dla aktualizuj.py.
cd "$(dirname "$0")" && git ls-files --cached --others --exclude-standard | grep -v -e '^pliki.txt$' -e '^zrob_liste.sh$' | sort | xargs sha256sum > pliki.txt
