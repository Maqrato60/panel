"""Baza SQLite planera (jeden plik w data/planer.db)."""
import os
import sqlite3
import threading

DATA_DIR = os.environ.get("PLANER_DATA", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
DB_PATH = os.path.join(DATA_DIR, "planer.db")

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS accounts (
    platform TEXT PRIMARY KEY,
    client_id TEXT, client_secret TEXT, redirect_uri TEXT,
    access_token TEXT, refresh_token TEXT, expires_at REAL,
    account_name TEXT
);
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT, description TEXT,
    file_path TEXT, file_name TEXT,
    publish_at TEXT,          -- UTC, ISO 8601
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS targets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    post_id INTEGER REFERENCES posts(id) ON DELETE CASCADE,
    platform TEXT,
    status TEXT,              -- waiting | running | done | error | cancelled
    run_at TEXT,              -- UTC, kiedy planer ma to wysłać
    attempts INTEGER DEFAULT 0,
    result TEXT, url TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS library (   -- zakładka Filmiki: filmy czekające na serwerze, bez terminu
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT, description TEXT,
    file_path TEXT, file_name TEXT, size INTEGER,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE COLLATE NOCASE,
    password_hash TEXT,
    email TEXT COLLATE NOCASE,      -- Gmail do „Zaloguj przez Google”
    is_admin INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS user_settings (user_id INTEGER, key TEXT, value TEXT, PRIMARY KEY (user_id, key));
CREATE TABLE IF NOT EXISTS user_accounts (   -- podłączone kanały danego użytkownika
    user_id INTEGER, platform TEXT,
    access_token TEXT, refresh_token TEXT, expires_at REAL, account_name TEXT,
    PRIMARY KEY (user_id, platform)
);
CREATE TABLE IF NOT EXISTS imports (   -- wpisy z kolejki na GitHubie, które już obsłużono
    id TEXT PRIMARY KEY,
    post_id INTEGER,
    note TEXT,
    imported_at TEXT
);
"""


_conn = None


def connect():
    """Jedno wspólne połączenie z bazą (chronione blokadą _lock).
    Wcześniej każde zapytanie otwierało nowe i część z nich zostawała otwarta,
    aż po kilku godzinach serwer dochodził do limitu plików („Too many open files”)."""
    global _conn
    if _conn is None:
        _conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA foreign_keys = ON")
    return _conn


def init():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with _lock:
        c = connect()
        c.executescript(SCHEMA)
        cols = [r[1] for r in c.execute("PRAGMA table_info(library)")]
        if "published" not in cols:   # 1 = film już jest na kanale, ma lecieć na live
            c.execute("ALTER TABLE library ADD COLUMN published INTEGER DEFAULT 0")
        for table in ("posts", "library"):
            if "user_id" not in [r[1] for r in c.execute(f"PRAGMA table_info({table})")]:
                c.execute(f"ALTER TABLE {table} ADD COLUMN user_id INTEGER DEFAULT 1")
        c.commit()
    _migrate_single_user()


def q(sql, args=(), one=False):
    with _lock:
        c = connect()
        try:
            rows = c.execute(sql, args).fetchall()
            c.commit()
        except Exception:
            c.rollback()
            raise
        if one:
            return rows[0] if rows else None
        return rows


def run(sql, args=()):
    with _lock:
        c = connect()
        try:
            cur = c.execute(sql, args)
            c.commit()
        except Exception:
            c.rollback()
            raise
        return cur.lastrowid


def get_setting(key, default=None):
    r = q("SELECT value FROM settings WHERE key=?", (key,), one=True)
    return r["value"] if r else default


def set_setting(key, value):
    run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value))


def get_account(platform):
    return q("SELECT * FROM accounts WHERE platform=?", (platform,), one=True)


def save_account(platform, **fields):
    if not get_account(platform):
        run("INSERT INTO accounts(platform) VALUES(?)", (platform,))
    for k, v in fields.items():
        run(f"UPDATE accounts SET {k}=? WHERE platform=?", (v, platform))


# ---------- użytkownicy ----------
PER_USER = ("timezone", "api_token", "live_url", "live_key", "live_on")


def _migrate_single_user():
    """Stary planer miał jedno hasło - robimy z niego konto „admin” (id 1) i przenosimy jego dane."""
    if q("SELECT 1 FROM users LIMIT 1", one=True) or not get_setting("password_hash"):
        return
    run("INSERT INTO users(id,username,password_hash,is_admin,created_at) VALUES(1,'admin',?,1,datetime('now'))",
        (get_setting("password_hash"),))
    for key in PER_USER:
        v = get_setting(key)
        if v is not None:
            uset(1, key, v)
    for a in q("SELECT * FROM accounts"):
        if a["access_token"]:
            save_uacc(1, a["platform"], access_token=a["access_token"], refresh_token=a["refresh_token"],
                      expires_at=a["expires_at"], account_name=a["account_name"])


def users():
    return q("SELECT * FROM users ORDER BY id")


def user(uid):
    return q("SELECT * FROM users WHERE id=?", (uid,), one=True) if uid else None


def user_by_name(name):
    return q("SELECT * FROM users WHERE username=?", ((name or "").strip(),), one=True)


def user_by_email(email):
    return q("SELECT * FROM users WHERE email=? AND email<>''", ((email or "").strip(),), one=True)


def uget(uid, key, default=None):
    r = q("SELECT value FROM user_settings WHERE user_id=? AND key=?", (uid, key), one=True)
    return r["value"] if r and r["value"] is not None else default


def uset(uid, key, value):
    run("INSERT INTO user_settings(user_id,key,value) VALUES(?,?,?) "
        "ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (uid, key, value))


def uid_by_setting(key, value):
    r = q("SELECT user_id FROM user_settings WHERE key=? AND value=?", (key, value), one=True)
    return r["user_id"] if r else None


def get_uacc(uid, platform):
    return q("SELECT * FROM user_accounts WHERE user_id=? AND platform=?", (uid, platform), one=True)


def save_uacc(uid, platform, **fields):
    if not get_uacc(uid, platform):
        run("INSERT INTO user_accounts(user_id,platform) VALUES(?,?)", (uid, platform))
    for k, v in fields.items():
        if k in ("access_token", "refresh_token", "expires_at", "account_name"):
            run(f"UPDATE user_accounts SET {k}=? WHERE user_id=? AND platform=?", (v, uid, platform))


def account_for(uid, platform):
    """Klucze aplikacji (wspólne, ustawia admin) + tokeny kanału danego użytkownika."""
    app_keys = get_account(platform)
    d = {k: (app_keys[k] if app_keys else None) for k in ("client_id", "client_secret", "redirect_uri")}
    u = get_uacc(uid, platform)
    for k in ("access_token", "refresh_token", "expires_at", "account_name"):
        d[k] = u[k] if u else None
    d["platform"] = platform
    return d


def access_problem(uid):
    """Czy konto może się zalogować? None = tak, inaczej komunikat dla użytkownika."""
    if uget(uid, "blocked") == "1":
        return "To konto ma zablokowany dostęp."
    until = uget(uid, "access_until")
    if until:
        from datetime import datetime, timezone
        try:
            if datetime.fromisoformat(until) <= datetime.now(timezone.utc):
                return "Twój dostęp wygasł – przedłużysz go na naszym Discordzie (zgłoszenie „Kup dostęp”)."
        except ValueError:
            pass
    return None

