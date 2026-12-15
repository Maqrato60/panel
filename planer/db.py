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


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with _lock, connect() as c:
        c.executescript(SCHEMA)


def q(sql, args=(), one=False):
    with _lock, connect() as c:
        cur = c.execute(sql, args)
        rows = cur.fetchall()
        c.commit()
        if one:
            return rows[0] if rows else None
        return rows


def run(sql, args=()):
    with _lock, connect() as c:
        cur = c.execute(sql, args)
        c.commit()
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
