"""Background reminder scheduling helpers for Windows Task Scheduler and CLI."""

from __future__ import annotations

import contextlib
import sqlite3
from datetime import date
from pathlib import Path

from collectiq.core.paths import get_database_path
from collectiq.services import alerts
from collectiq.utils.logger import get_logger

_log = get_logger("collectiq.scheduler")


def run_scheduled_check(
    db_path: Path | None = None,
    today: date | None = None,
) -> int:
    """Run one reminder check against the local database if it exists.

    Returns the number of active reminders evaluated, or ``0`` if no local
    database has been created yet. Properly closes the SQLite connection.
    """
    target = db_path or get_database_path()
    if not target.exists():
        _log.info("Database not found at %s; skipping scheduled check.", target)
        return 0
    check_day = today or date.today()
    with contextlib.closing(sqlite3.connect(target)) as db:
        active = alerts.check(db, check_day)
    _log.info("Evaluated %d active reminders for %s.", len(active), check_day)
    return len(active)


def build_task_command(repo_root: Path) -> tuple[Path, str, Path]:
    """Return ``(pythonw_path, arguments, working_dir)`` for Windows Task Scheduler."""
    resolved = repo_root.resolve()
    pythonw = resolved / ".venv" / "Scripts" / "pythonw.exe"
    return pythonw, "-m collectiq.services.scheduler", resolved


if __name__ == "__main__":
    run_scheduled_check()
