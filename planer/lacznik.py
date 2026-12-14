"""Łącznik z GitHubem: planer co jakiś czas czyta plik z kolejką w Twoim repo
i sam planuje filmy, które Claude (albo Ty) tam wrzucił.

Plik kolejki (domyślnie kolejka/kolejka.json) to lista wpisów:
[
  {
    "id": "nintendo-2026-12-19",          # unikalny - każdy wpis importuje się tylko raz
    "file": "nintendo-draw-my-life.mp4",  # ścieżka w repo
    "title": "Tytuł",
    "description": "Opis z #hasztagami",
    "publish_at": "2026-12-19T18:00",     # czas lokalny planera (albo ISO z przesunięciem)
    "platforms": ["youtube", "tiktok"]    # opcjonalnie; domyślnie wszystkie podłączone
  }
]
"""
import json
import logging
import os
import posixpath
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import requests

import db

log = logging.getLogger("planer.lacznik")

DEFAULTS = {
    "gh_repo": "maqrato60/panel",
    "gh_branch": "claude/confident-bardeen-w7qaxx",
    "gh_queue": "kolejka/kolejka.json",
}
ALLOWED_EXT = {".mp4", ".mov", ".webm", ".m4v"}
INTERVAL = timedelta(minutes=10)


def cfg(key):
    return db.get_setting(key, DEFAULTS.get(key, ""))


def enabled():
    return db.get_setting("gh_enabled") == "1"


def _headers():
    tok = db.get_setting("gh_token")
    return {"Authorization": f"token {tok}"} if tok else {}


def _raw(path):
    return f"https://raw.githubusercontent.com/{cfg('gh_repo')}/{quote(cfg('gh_branch'), safe='')}/{quote(path)}"


def _parse_when(s, tz):
    dt = datetime.fromisoformat(s.strip())
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(timezone.utc)


def _safe_path(p):
    p = posixpath.normpath(str(p or "")).lstrip("/")
    if not p or p.startswith("..") or "/../" in f"/{p}/":
        raise ValueError(f"zła ścieżka pliku: {p!r}")
    if os.path.splitext(p)[1].lower() not in ALLOWED_EXT:
        raise ValueError(f"nieobsługiwany typ pliku: {p}")
    return p


def _download(path):
    ext = os.path.splitext(path)[1].lower()
    dest = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    with requests.get(_raw(path), headers=_headers(), stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    return dest


def sync(schedule, connected, tz, utcnow):
    """Pobiera kolejkę i planuje nowe wpisy.
    schedule(file_path, file_name, title, description, publish_at_utc, platforms) -> post_id
    connected() -> lista podłączonych platform."""
    added, skipped, errors = [], [], []
    try:
        r = requests.get(_raw(cfg("gh_queue")), headers=_headers(), timeout=30)
        if r.status_code == 404:
            raise RuntimeError(f"nie znalazłem pliku {cfg('gh_queue')} w {cfg('gh_repo')} ({cfg('gh_branch')})")
        r.raise_for_status()
        items = r.json()
        if not isinstance(items, list):
            raise RuntimeError("plik kolejki musi być listą [ ... ]")
    except Exception as e:  # noqa: BLE001
        return _finish(utcnow, [], [], [f"Kolejka: {e}"])

    conn = connected()
    for it in items:
        iid = str(it.get("id") or "").strip() if isinstance(it, dict) else ""
        if not iid:
            errors.append("wpis bez „id” - pomijam")
            continue
        if db.q("SELECT 1 FROM imports WHERE id=?", (iid,), one=True):
            continue
        try:
            path = _safe_path(it.get("file"))
            when = _parse_when(it.get("publish_at", ""), tz)
            if when < utcnow() - timedelta(minutes=5):
                db.run("INSERT INTO imports(id,post_id,note,imported_at) VALUES(?,?,?,?)",
                       (iid, None, "pominięty: termin już minął", utcnow().isoformat()))
                skipped.append(f"{iid}: termin już minął")
                continue
            want = it.get("platforms") or conn
            pfs = [p for p in want if p in conn]
            if not pfs:
                # nic nie jest podłączone - spróbujemy przy następnym sprawdzeniu
                skipped.append(f"{iid}: brak podłączonych platform ({', '.join(want) or '-'})")
                continue
            stored = _download(path)
            pid = schedule(stored, posixpath.basename(path), str(it.get("title", ""))[:100],
                           str(it.get("description", ""))[:5000], when, pfs)
            db.run("INSERT INTO imports(id,post_id,note,imported_at) VALUES(?,?,?,?)",
                   (iid, pid, "zaplanowano", utcnow().isoformat()))
            added.append(f"{iid} → {when.astimezone(tz).strftime('%d.%m %H:%M')} ({', '.join(pfs)})")
        except ValueError as e:
            # zły wpis (ścieżka, typ pliku, data) - zapamiętaj, żeby nie zgłaszać go co 10 minut
            db.run("INSERT INTO imports(id,post_id,note,imported_at) VALUES(?,?,?,?)",
                   (iid, None, f"błąd: {e}", utcnow().isoformat()))
            errors.append(f"{iid}: {e}")
        except Exception as e:  # noqa: BLE001
            errors.append(f"{iid}: {e} (spróbuję ponownie)")
    return _finish(utcnow, added, skipped, errors)


def _finish(utcnow, added, skipped, errors):
    res = {"at": utcnow().isoformat(), "added": added, "skipped": skipped, "errors": errors}
    db.set_setting("gh_last", json.dumps(res, ensure_ascii=False))
    log.info("Łącznik: dodano %d, pominięto %d, błędy %d", len(added), len(skipped), len(errors))
    return res


def last():
    try:
        return json.loads(db.get_setting("gh_last") or "null")
    except ValueError:
        return None


def due(utcnow):
    if not enabled():
        return False
    lr = last()
    if not lr:
        return True
    try:
        return datetime.fromisoformat(lr["at"]) < utcnow() - INTERVAL
    except (KeyError, ValueError):
        return True
