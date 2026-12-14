"""Automatyczna aktualizacja planera z GitHuba (uruchamiana przez start.bat).

Pobiera listę plików (pliki.txt) z sumami SHA-256 i ściąga tylko te, które się zmieniły.
Nie rusza danych (Dokumenty\\Planer), pliku .env ani start.bat.
Brak internetu = planer startuje bez aktualizacji.
"""
import hashlib
import os
import sys
from urllib.parse import quote

import requests

REPO = "maqrato60/panel"
BRANCH = "claude/confident-bardeen-w7qaxx"
BASE = f"https://raw.githubusercontent.com/{REPO}/{quote(BRANCH, safe='')}/planer/"


def base_for_latest_commit():
    """Adres plików z najnowszego commita (omija kilkuminutowy cache GitHuba dla gałęzi)."""
    try:
        r = requests.get(f"https://api.github.com/repos/{REPO}/commits/{quote(BRANCH, safe='')}",
                         headers={"Accept": "application/vnd.github.sha"}, timeout=10)
        sha_ = r.text.strip()
        if r.ok and len(sha_) == 40:
            return f"https://raw.githubusercontent.com/{REPO}/{sha_}/planer/"
    except Exception:
        pass
    return BASE
HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = {"start.bat", ".env"}


def sha(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def main():
    base = base_for_latest_commit()
    try:
        r = requests.get(base + "pliki.txt", timeout=10)
        r.raise_for_status()
    except Exception as e:
        print(f"Aktualizacja pominięta (brak połączenia z GitHubem): {e.__class__.__name__}")
        return
    changed = []
    for line in r.text.splitlines():
        if not line.strip():
            continue
        digest, rel = line.split("  ", 1)
        rel = rel.strip()
        if rel in SKIP or rel.startswith(("/", "..")) or ".." in rel.split("/"):
            continue
        dest = os.path.join(HERE, *rel.split("/"))
        if sha(dest) == digest:
            continue
        try:
            f = requests.get(base + quote(rel), timeout=30)
            f.raise_for_status()
        except Exception:
            print(f"  nie udało się pobrać {rel}")
            continue
        if hashlib.sha256(f.content).hexdigest() != digest:
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as out:
            out.write(f.content)
        changed.append(rel)
    if changed:
        print("Zaktualizowano: " + ", ".join(changed))
    else:
        print("Planer jest aktualny.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # aktualizacja nigdy nie blokuje startu
        print(f"Aktualizacja pominięta: {e}", file=sys.stderr)
