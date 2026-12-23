"""SQLite connection helpers with foreign-key enforcement and schema setup."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from collectiq.core.paths import get_database_path
from collectiq.database.schema import initialize_core_schema


def connect(path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection, enable foreign keys, and initialize core tables."""
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    initialize_core_schema(db)
    return db


def open_readonly(path: str | Path) -> sqlite3.Connection:
    """Open an existing SQLite file in read-only URI mode."""
    resolved = Path(path).resolve()
    return sqlite3.connect(resolved.as_uri() + "?mode=ro", uri=True)


def open_default_database() -> sqlite3.Connection:
    """Open (and create if needed) ``%LOCALAPPDATA%\\CollectIQ\\demo.sqlite``."""
    return connect(get_database_path(create_dir=True))


def get_database_file(db: sqlite3.Connection) -> Path:
    """Return the filesystem path of the primary attached SQLite database."""
    return Path(db.execute("PRAGMA database_list").fetchone()[2])
