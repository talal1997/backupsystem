from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, g


SCHEMA_SQL = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS app_kv (
  k TEXT PRIMARY KEY,
  v BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS files (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  original_name TEXT NOT NULL,
  content_type TEXT,
  size_bytes INTEGER NOT NULL,
  stored_name TEXT NOT NULL,
  nonce BLOB NOT NULL,
  uploaded_at TEXT NOT NULL,
  share_token TEXT UNIQUE,
  share_created_at TEXT
);
"""


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def get_db(app: Flask) -> sqlite3.Connection:
    if "db" not in g:
        g.db = _connect(Path(app.config["DB_PATH"]))
    return g.db  # type: ignore[return-value]


def close_db(_: Any) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app: Flask) -> None:
    Path(app.config["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["STORAGE_DIR"]).mkdir(parents=True, exist_ok=True)

    with _connect(Path(app.config["DB_PATH"])) as conn:
        conn.executescript(SCHEMA_SQL)

    app.teardown_appcontext(close_db)


