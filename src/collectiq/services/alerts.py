"""Smart alert staging and deduplicated reminder logging."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Iterator

from collectiq.ai import forecast
from collectiq.database import ledger
from collectiq.services import importer


def stage(days_left: int, high: bool = False) -> str | None:
    """Map days remaining until due date (and high-risk flag) to a reminder stage."""
    if days_left < -30:
        return "Critical overdue"
    if days_left < -7:
        return "Urgent overdue"
    if days_left < 0:
        return "Overdue"
    if days_left == 0:
        return "Due today"
    if days_left == 1:
        return "Due tomorrow"
    if days_left == 2:
        return "Call preview"
    if days_left == 3:
        return "Three days"
    if days_left <= 7:
        return "Advance"
    if days_left == 8:
        return "Early"
    if high and days_left <= 14:
        return "High risk"
    return None


def current(
    db: sqlite3.Connection,
    today: date,
) -> Iterator[tuple[str, str, str, int, str]]:
    """Yield active reminder tuples for open imported invoices as of ``today``."""
    rows = ledger.get_report_rows(db, order_by="due, invoice")
    bands = {item[0]: item[5] for item in forecast.predict(rows, db)}
    for _, inv, issued, _, due, total, paid, _ in rows:
        if paid >= total or issued > str(today):
            continue
        band = bands[inv]
        kind = stage((date.fromisoformat(due) - today).days, band == "High")
        if kind:
            yield (inv, due, kind, total - paid, band)


def check(
    db: sqlite3.Connection,
    today: date,
) -> list[tuple[str, str, str, int, str]]:
    """Compute active reminders and insert unseen entries into ``reminder_log``."""
    importer.setup(db)
    active = list(current(db, today))
    ledger.insert_reminder_entries(db, [(*row, str(today)) for row in active])
    return active


if __name__ == "__main__":
    from collectiq.services.scheduler import run_scheduled_check

    run_scheduled_check()
