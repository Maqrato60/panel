"""Klucze aplikacji z pliku .env (zamiast wpisywania ich na stronie).

Plik leży w folderze programu, obok start.bat i app.py.
Planer sam go tworzy (pusty) przy starcie.
Zmiany w pliku są wczytywane same, bez restartu.
"""
import os

import db

_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
_OLD = os.path.join(os.path.dirname(os.path.abspath(db.DATA_DIR)), ".env")  # poprzednie miejsce
PATH = os.environ.get("PLANER_ENV") or (_OLD if os.path.exists(_OLD) and not os.path.exists(_HERE) else _HERE)

# zmienna w .env -> (platforma, pole w bazie)
KEYS = {
    "YOUTUBE_CLIENT_ID": ("youtube", "client_id"),
    "YOUTUBE_CLIENT_SECRET": ("youtube", "client_secret"),
    "YOUTUBE_REDIRECT_URI": ("youtube", "redirect_uri"),
    "TIKTOK_CLIENT_KEY": ("tiktok", "client_id"),
    "TIKTOK_CLIENT_SECRET": ("tiktok", "client_secret"),
    "TIKTOK_REDIRECT_URI": ("tiktok", "redirect_uri"),
}

TEMPLATE = """# Klucze planera. Wpisz wartości po znaku = (bez cudzysłowów i spacji).
# Ten plik zostaje tylko na Twoim komputerze - nikomu go nie wysyłaj.
# Po zapisaniu odśwież stronę „Połączenia” i kliknij „Połącz konto”.

# YouTube (console.cloud.google.com -> APIs & Services -> Credentials)
YOUTUBE_CLIENT_ID=
YOUTUBE_CLIENT_SECRET=
# zostaw puste = http://localhost:5000/oauth/youtube/callback (albo adres serwera)
YOUTUBE_REDIRECT_URI=

# TikTok (developers.tiktok.com -> Manage apps -> Twoja aplikacja)
TIKTOK_CLIENT_KEY=
TIKTOK_CLIENT_SECRET=
# ten sam adres co w Login Kit -> Redirect URI
TIKTOK_REDIRECT_URI=
"""

_mtime = None


def ensure():
    """Tworzy pusty szablon .env, jeśli go nie ma."""
    if not os.path.exists(PATH):
        os.makedirs(os.path.dirname(PATH), exist_ok=True)
        with open(PATH, "w", encoding="utf-8") as f:
            f.write(TEMPLATE)


def read():
    vals = {}
    try:
        with open(PATH, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if k.strip() in KEYS and v:
                    vals[k.strip()] = v
    except OSError:
        pass
    return vals


def apply(default_redirect=None):
    """Wczytuje .env do bazy, jeśli plik się zmienił. Zwraca liczbę zapisanych pól."""
    global _mtime
    try:
        m = os.path.getmtime(PATH)
    except OSError:
        return 0
    if m == _mtime:
        return 0
    _mtime = m
    per = {}
    for k, v in read().items():
        pf, field = KEYS[k]
        per.setdefault(pf, {})[field] = v
    n = 0
    for pf, fields in per.items():
        acc = db.get_account(pf)
        if "redirect_uri" not in fields and not (acc and acc["redirect_uri"]) and default_redirect:
            r = default_redirect(pf)
            if r:
                fields["redirect_uri"] = r
        changed = {k: v for k, v in fields.items() if not acc or acc[k] != v}
        if changed:
            db.save_account(pf, **changed)
            n += len(changed)
    return n
