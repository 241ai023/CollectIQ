"""SQLite database backup and validated restore operations."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Callable

from collectiq.database.connection import open_readonly
from collectiq.database.schema import REQUIRED_BACKUP_TABLES, get_table_columns


def backup(db: sqlite3.Connection, path: str | Path) -> None:
    """Create a new SQLite backup file without overwriting an existing file."""
    target = Path(path)
    with target.open("xb"):
        pass
    out = sqlite3.connect(target)
    try:
        db.backup(out)
    finally:
        out.close()


def restore(
    db: sqlite3.Connection,
    path: str | Path,
    weights_validator: Callable[[sqlite3.Connection], None] | None = None,
) -> None:
    """Validate a compatible CollectIQ backup and replace the active database."""
    src = open_readonly(path)
    try:
        if src.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Damaged backup")
        for table in REQUIRED_BACKUP_TABLES:
            src_cols = get_table_columns(src, table)
            dst_cols = get_table_columns(db, table)
            if not src_cols or src_cols != dst_cols:
                raise ValueError("Use a CollectIQ v0.8 backup.")
        if not src.execute("SELECT 1 FROM users WHERE role = 'Admin'").fetchone():
            raise ValueError("Missing administrator")
        if weights_validator is not None:
            weights_validator(src)
        else:
            active_row = src.execute(
                "SELECT v FROM preferences WHERE k = 'active'"
            ).fetchone()
            active_version = json.loads(active_row[0]) if active_row else 0
            if active_version:
                build = src.execute(
                    "SELECT weights FROM builds WHERE id = ?",
                    (active_version,),
                ).fetchone()
                if not build or not build[0]:
                    raise ValueError("Active model weights are missing in backup.")
        src.backup(db)
    finally:
        src.close()
