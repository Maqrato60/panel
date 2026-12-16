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
        c.commit()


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
