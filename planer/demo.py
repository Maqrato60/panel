"""Konto demo: każdy odwiedzający dostaje własne, tymczasowe konto z przykładowymi filmami.
Demo tylko pokazuje panel - nic nie zapisuje, nic nie wysyła na YouTube ani TikToka i znika po DEMO_HOURS.
Przykładowe filmy to krótkie kolorowe klipy generowane raz przez ffmpeg (wspólne dla wszystkich demo)."""
import os, secrets, shutil, subprocess, threading, time
from datetime import datetime, timedelta, timezone

import db

DEMO_HOURS = 24
MAX_ACTIVE = 50            # tyle kont demo naraz, potem przycisk prosi o chwilę cierpliwości
PER_IP_SECONDS = 600       # jedno nowe demo z adresu IP na 10 minut
DEMO_DIR = os.path.join(db.DATA_DIR, "demo")
CLIPS = [("0x2a43d4", "cobalt"), ("0xd9302a", "red"), ("0x1d7d47", "green"), ("0xe8a33d", "amber"), ("0x18202e", "ink")]

_ip_seen = {}
_lock = threading.Lock()

# (dni od teraz, godzina, tytuł, opis, platformy, status)  status: waiting = w kalendarzu, done = już wyszło
POSTS = [
    (0, 18, "Jak zaplanować tydzień shortów w 5 minut", "Cały tydzień filmów ustawiony w jedno popołudnie.", ("youtube", "tiktok"), "waiting"),
    (1, 12, "3 błędy, przez które short nie ma wyświetleń", "Pierwsza sekunda, napisy i długość.", ("youtube", "tiktok"), "waiting"),
    (2, 12, "Najlepsza godzina na publikację", "Sprawdziłem 30 dni statystyk.", ("youtube",), "waiting"),
    (3, 17, "Kulisy: tak montuję jeden film", "Od nagrania do gotowego shorta.", ("tiktok",), "waiting"),
    (5, 12, "Pytania od widzów #4", "Odpowiadam na wasze komentarze.", ("youtube", "tiktok"), "waiting"),
    (-1, 12, "Mój pierwszy short z Planera", "Wyszedł sam, gdy spałem.", ("youtube", "tiktok"), "done"),
    (-2, 18, "Seria: 30 dni shortów – dzień 1", "Startujemy z serią.", ("youtube",), "done"),
]
LIBRARY = [("Zapas na weekend – film 1", "Gotowy, czeka na termin."), ("Zapas na weekend – film 2", "")]


def is_demo(uid):
    return bool(uid and db.uget(uid, "demo"))


def expires(uid):
    v = db.uget(uid, "demo")
    try:
        return datetime.fromisoformat(v)
    except (TypeError, ValueError):
        return None


def clip(i):
    """Ścieżka przykładowego klipu (tworzy go przy pierwszym użyciu; bez ffmpeg zwraca ścieżkę bez pliku)."""
    color, name = CLIPS[i % len(CLIPS)]
    path = os.path.join(DEMO_DIR, f"demo-{name}.mp4")
    if not os.path.exists(path) and shutil.which("ffmpeg"):
        os.makedirs(DEMO_DIR, exist_ok=True)
        tmp = path + ".tmp.mp4"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-f", "lavfi", "-i", f"color=c={color}:s=360x640:d=4:r=24",
               "-vf", "drawbox=x=60:y=200:w=240:h=240:color=white@0.85:t=fill,"
                      "drawbox=x=140:y=270:w=90:h=100:color=" + color + ":t=fill,"
                      "drawbox=x=0:y='mod(t*160,640)':w=360:h=6:color=white@0.5:t=fill",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
        try:
            subprocess.run(cmd, check=True, timeout=60)
            os.replace(tmp, path)
        except (subprocess.SubprocessError, OSError):
            pass
    return path


def too_many(ip):
    with _lock:
        now = time.time()
        for k in [k for k, t in _ip_seen.items() if now - t > PER_IP_SECONDS]:
            _ip_seen.pop(k, None)
        if ip and ip in _ip_seen:
            return "Demo z tego adresu było przed chwilą – spróbuj za kilka minut albo użyj tego, które masz."
        active = db.q("SELECT COUNT(*) AS n FROM user_settings WHERE key='demo'", one=True)["n"]
        if active >= MAX_ACTIVE:
            return "Teraz testuje bardzo dużo osób – spróbuj za kilka minut."
        if ip:
            _ip_seen[ip] = now
    return None


def create(tz):
    """Zakłada konto demo z przykładowymi danymi. Zwraca id użytkownika."""
    now = datetime.now(timezone.utc)
    name = "demo-" + secrets.token_hex(3)
    while db.user_by_name(name):
        name = "demo-" + secrets.token_hex(3)
    uid = db.run("INSERT INTO users(username,password_hash,email,is_admin,created_at) VALUES(?,?,NULL,0,?)",
                 (name, None, now.isoformat()))
    db.uset(uid, "demo", (now + timedelta(hours=DEMO_HOURS)).isoformat())
    local_today = now.astimezone(tz).replace(minute=0, second=0, microsecond=0)
    for i, (day, hour, title, desc, platforms, status) in enumerate(POSTS):
        at = local_today.replace(hour=hour) + timedelta(days=day)
        if status == "waiting" and at <= now:
            at += timedelta(days=1)
        at = at.astimezone(timezone.utc)
        pid = db.run("INSERT INTO posts(title,description,file_path,file_name,publish_at,created_at,user_id) "
                     "VALUES(?,?,?,?,?,?,?)", (title, desc, clip(i), f"film-{i + 1}.mp4", at.isoformat(), now.isoformat(), uid))
        for p in platforms:
            db.run("INSERT INTO targets(post_id,platform,status,run_at,result,url,updated_at) VALUES(?,?,?,?,?,?,?)",
                   (pid, p, status, at.isoformat(), None, None, now.isoformat()))
    for j, (title, desc) in enumerate(LIBRARY):
        path = clip(j + 3)
        db.run("INSERT INTO library(title,description,file_path,file_name,size,created_at,published,user_id) "
               "VALUES(?,?,?,?,?,?,0,?)", (title, desc, path, f"zapas-{j + 1}.mp4",
                                           os.path.getsize(path) if os.path.exists(path) else 0, now.isoformat(), uid))
    return uid


def delete(uid):
    """Usuwa konto demo z bazy. Pliki klipów są wspólne – zostają."""
    for p in db.q("SELECT id FROM posts WHERE user_id=?", (uid,)):
        db.run("DELETE FROM targets WHERE post_id=?", (p["id"],))
    for t in ("posts", "library", "user_settings", "user_accounts"):
        db.run(f"DELETE FROM {t} WHERE user_id=?", (uid,))
    db.run("DELETE FROM users WHERE id=?", (uid,))


def cleanup():
    """Kasuje wygasłe konta demo (wołane co kilkanaście sekund z wątku planera)."""
    now = datetime.now(timezone.utc)
    for r in db.q("SELECT user_id, value FROM user_settings WHERE key='demo'"):
        try:
            gone = datetime.fromisoformat(r["value"]) <= now
        except (TypeError, ValueError):
            gone = True
        if gone:
            delete(r["user_id"])


# zapytanie SQL: cele (targets) należące do kont demo – planer ich nigdy nie wysyła
DEMO_POSTS_SQL = ("SELECT p.id FROM posts p JOIN user_settings s ON s.user_id=p.user_id AND s.key='demo'")
