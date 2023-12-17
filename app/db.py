"""SQLite persistence. Single-file DB so sessions, cases and settings survive
restarts (swap for Postgres/Redis in production). Path is configurable via the
CHATBOT_DB env var; defaults to ./data/chatbot.db."""
import os
import sqlite3
from contextlib import contextmanager

_DB_PATH = os.getenv("CHATBOT_DB") or os.path.join(
    os.path.dirname(__file__), "..", "data", "chatbot.db"
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    lead       TEXT NOT NULL,
    transcript TEXT NOT NULL,
    handed_off INTEGER NOT NULL DEFAULT 0,
    category   TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cases (
    id           TEXT PRIMARY KEY,
    session_id   TEXT,
    lead         TEXT,
    matter       TEXT,
    priority     TEXT,
    queue        TEXT,
    last_message TEXT,
    status       TEXT NOT NULL DEFAULT 'waiting',
    operator     TEXT,
    notes        TEXT NOT NULL DEFAULT '[]',
    created_at   TEXT NOT NULL,
    claimed_at   TEXT,
    resolved_at  TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""

def _ensure_dir():
    d = os.path.dirname(os.path.abspath(_DB_PATH))
    os.makedirs(d, exist_ok=True)


def _migrate(conn):
    """Add columns introduced after a DB was first created (idempotent)."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(sessions)")}
    if "category" not in cols:
        conn.execute("ALTER TABLE sessions ADD COLUMN category TEXT")


@contextmanager
def connect():
    """Yield a connection with row access by name; commits on success.

    Schema creation runs on every connection. It's all CREATE TABLE IF NOT
    EXISTS plus an idempotent column check, so it's cheap and — importantly —
    self-healing: if the DB file is reset or recreated underneath a running
    process, the next connection re-creates the tables instead of failing.
    """
    _ensure_dir()
    conn = sqlite3.connect(_DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(_SCHEMA)
        _migrate(conn)
        yield conn
        conn.commit()
    finally:
        conn.close()


def reset_for_tests():
    """Drop all rows (used by the test suite)."""
    with connect() as c:
        c.executescript(
            "DELETE FROM sessions; DELETE FROM cases; DELETE FROM settings;"
        )
