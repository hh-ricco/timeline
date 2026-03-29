"""SQLite database layer for Timeline Skill."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "timeline.db"


def get_db_path() -> Path:
    """Return database path from env or default."""
    return Path(os.environ.get("TIMELINE_DB_PATH", str(DEFAULT_DB_PATH)))


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a connection with row factory enabled."""
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db(db_path: Path | None = None) -> None:
    """Initialize database schema."""
    conn = get_connection(db_path)
    with conn:
        conn.executescript(SCHEMA_PATH.read_text())
    conn.close()
