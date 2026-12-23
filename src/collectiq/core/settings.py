"""Persistent user preferences stored in the local SQLite database."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from collectiq.core.config import DEFAULT_PREFERENCES
from collectiq.database.schema import ensure_preference_tables


def setup(db: sqlite3.Connection) -> None:
    """Ensure the preferences and model-build tables exist."""
    ensure_preference_tables(db)


def prefs(db: sqlite3.Connection | None) -> dict[str, Any]:
    """Load shared preferences merged over built-in defaults."""
    values: dict[str, Any] = dict(DEFAULT_PREFERENCES)
    if db is not None:
        ensure_preference_tables(db)
        rows = db.execute("SELECT k, v FROM preferences").fetchall()
        values.update({key: json.loads(raw) for key, raw in rows})
    return values


def save(db: sqlite3.Connection, **kwargs: Any) -> None:
    """Persist one or more preference key-value pairs as JSON."""
    ensure_preference_tables(db)
    with db:
        db.executemany(
            "INSERT OR REPLACE INTO preferences VALUES (?, ?)",
            [(key, json.dumps(value)) for key, value in kwargs.items()],
        )
