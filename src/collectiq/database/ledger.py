"""Database seeding and repository queries for CollectIQ."""

from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from typing import Any, Iterable, Iterator, Sequence

# Re-export auth and connect helpers for convenient access where appropriate.
from collectiq.core.authentication import login, register
from collectiq.core.config import DEMO_SEED
from collectiq.database.connection import connect
from collectiq.database.schema import (
    ensure_alert_tables,
    ensure_audio_tables,
    ensure_phone_tables,
    ensure_preference_tables,
    ensure_report_tables,
    table_exists,
)

__all__ = [
    "connect",
    "register",
    "login",
    "seed",
    "queue",
    "get_trader_payment_history",
    "get_report_rows",
    "count_report_rows",
    "get_trader_and_original_due",
    "save_report_records",
    "get_reminder_log",
    "get_unshown_reminder_keys",
    "insert_reminder_entries",
    "mark_reminders_read",
    "mark_reminders_shown",
    "log_audio_demo",
    "get_audio_demo_history",
    "log_phone_test",
    "get_phone_tests",
    "get_last_trial_sid",
    "update_phone_test_status",
    "update_trial_reply",
    "insert_model_build",
    "list_model_builds",
    "get_model_build_stats",
    "get_model_build_weights",
    "fetch_table_desc",
]


def seed(db: sqlite3.Connection, today: date) -> None:
    """Seed the synthetic demonstration dataset if no traders exist yet.

    Generates 630 historical settled invoices and 7 open invoices (INR 360,000
    total outstanding) deterministically using seed 42.
    """
    rng = random.Random(DEMO_SEED)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM traders").fetchone():
            return
        languages = ["English", "Tamil", "Hindi"]
        for index, (letter, offset) in enumerate(zip("ABCDEFG", [2, 2, 2, 6, 7, 7, 8])):
            name = f"Trader {letter}"
            db.execute(
                "INSERT INTO traders VALUES (?, ?)",
                (name, languages[index % 3]),
            )
            for n in range(90):
                issued = today - timedelta(days=182 - n * 145 // 90)
                revised = rng.randint(1, 3) if letter == "B" else 0
                due = issued + timedelta(days=7 + revised)
                delay = {
                    "A": 0,
                    "B": rng.choice([0, 0, 2]),
                    "C": rng.randint(8, 24),
                    "D": int(n % 7 == 0),
                    "E": rng.randint(2, 4),
                    "F": 0,
                    "G": 26 if n == 35 else 0,
                }[letter]
                paid = due + timedelta(days=delay)
                if paid >= today:
                    # Keep exactly seven open invoices in the guide's demonstration.
                    continue
                key = f"{letter}-{n:03}"
                amount = rng.randint(10, 90) * 1000
                db.execute(
                    "INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        key,
                        name,
                        issued.isoformat(),
                        (issued + timedelta(days=7)).isoformat(),
                        due.isoformat(),
                        amount,
                    ),
                )
                partial = letter == "F" and n % 4 == 0 and paid + timedelta(days=4) < today
                if partial:
                    db.execute(
                        "INSERT INTO payments VALUES (?, ?, ?)",
                        (key, paid.isoformat(), amount // 2),
                    )
                    amount //= 2
                    paid += timedelta(days=4)
                db.execute(
                    "INSERT INTO payments VALUES (?, ?, ?)",
                    (key, paid.isoformat(), amount),
                )
            due = today + timedelta(days=offset)
            original = due - timedelta(days=4 if letter == "B" else 0)
            open_amount = (50, 60, 80, 35, 42, 55, 38)[index] * 1000
            db.execute(
                "INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?)",
                (
                    f"{letter}-100",
                    name,
                    (today - timedelta(days=15)).isoformat(),
                    original.isoformat(),
                    due.isoformat(),
                    open_amount,
                ),
            )


def queue(
    db: sqlite3.Connection,
    today: date,
) -> Iterator[tuple[str, str, str, int, int, str, str]]:
    """Yield open demo queue rows ordered by due date and trader."""
    rows = db.execute(
        "SELECT trader, id, due, original_due, remaining "
        "FROM balances WHERE remaining > 0 ORDER BY due, trader"
    )
    for trader, key, due, original, amount in rows:
        days_left = (date.fromisoformat(due) - today).days
        if days_left == 2:
            action = "Call preview"
        elif days_left < 0:
            action = "Overdue"
        elif days_left == 0:
            action = "Due today"
        elif days_left <= 8:
            action = "Popup"
        else:
            action = "Upcoming"
        yield trader, key, due, amount, days_left, action, original


def get_trader_payment_history(
    db: sqlite3.Connection,
    trader_name: str,
) -> list[tuple[Any, ...]]:
    """Return payment history rows for a demo trader, newest payment first."""
    return db.execute(
        """
        SELECT i.id, i.issued, i.due, p.paid_on, p.amount
        FROM invoices i
        JOIN payments p ON p.invoice = i.id
        WHERE i.trader = ?
        ORDER BY p.paid_on DESC
        """,
        (trader_name,),
    ).fetchall()


def get_report_rows(
    db: sqlite3.Connection,
    order_by: str = "invoice",
) -> list[tuple[Any, ...]]:
    """Return imported report rows ordered by an allow-listed sort expression."""
    allowed_orders = {
        "invoice": "invoice",
        "due, invoice": "due, invoice",
        "issued DESC, invoice": "issued DESC, invoice",
        "none": "",
    }
    clause = allowed_orders.get(order_by)
    if clause is None:
        raise ValueError(f"Unsupported sort order: {order_by}")
    ensure_report_tables(db)
    sql = "SELECT * FROM report_rows" + (f" ORDER BY {clause}" if clause else "")
    return db.execute(sql).fetchall()


def count_report_rows(db: sqlite3.Connection) -> int:
    """Return the number of imported invoice rows saved locally."""
    ensure_report_tables(db)
    return db.execute("SELECT count(*) FROM report_rows").fetchone()[0]


def get_trader_and_original_due(
    db: sqlite3.Connection,
    invoice_id: str,
) -> tuple[str, str]:
    """Return ``(trader, original_due)`` for a saved imported invoice."""
    return db.execute(
        "SELECT trader, original FROM report_rows WHERE invoice = ?",
        (invoice_id,),
    ).fetchone()


def save_report_records(
    db: sqlite3.Connection,
    records: Sequence[tuple[str, str, str, str, str, int, int, str]],
) -> int:
    """Atomically insert new validated invoice records, rejecting conflicts.

    Returns the number of newly inserted rows.
    """
    ensure_report_tables(db)
    with db:
        db.execute("BEGIN IMMEDIATE")
        added = 0
        for record in records:
            existing = db.execute(
                "SELECT * FROM report_rows WHERE invoice = ?",
                (record[1],),
            ).fetchone()
            if existing and existing != record:
                raise ValueError(
                    f"Conflict with saved invoice {record[1]}. No changes saved."
                )
            if not existing:
                db.execute(
                    "INSERT INTO report_rows VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    record,
                )
                added += 1
    return added


def insert_reminder_entries(
    db: sqlite3.Connection,
    entries: Iterable[tuple[str, str, str, int, str, str]],
) -> None:
    """Insert new reminder log rows, ignoring existing ``(invoice, due, kind)`` keys."""
    ensure_alert_tables(db)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.executemany(
            "INSERT OR IGNORE INTO reminder_log VALUES (?, ?, ?, ?, ?, ?, 0, 0)",
            list(entries),
        )


def get_reminder_log(db: sqlite3.Connection) -> list[tuple[Any, ...]]:
    """Return reminder history ordered newest first."""
    ensure_alert_tables(db)
    return db.execute(
        "SELECT created, invoice, due, kind, balance, band, seen "
        "FROM reminder_log ORDER BY rowid DESC"
    ).fetchall()


def get_unshown_reminder_keys(db: sqlite3.Connection) -> set[tuple[str, str, str]]:
    """Return ``(invoice, due, kind)`` tuples not yet displayed in a popup."""
    ensure_alert_tables(db)
    return set(db.execute("SELECT invoice, due, kind FROM reminder_log WHERE shown = 0"))


def mark_reminders_shown(
    db: sqlite3.Connection,
    keys: Iterable[tuple[str, str, str]],
) -> None:
    """Mark the given reminder entries as having been displayed."""
    ensure_alert_tables(db)
    with db:
        db.executemany(
            "UPDATE reminder_log SET shown = 1 WHERE invoice = ? AND due = ? AND kind = ?",
            list(keys),
        )


def mark_reminders_read(db: sqlite3.Connection) -> None:
    """Mark all reminder history entries as seen and shown."""
    ensure_alert_tables(db)
    with db:
        db.execute("UPDATE reminder_log SET seen = 1, shown = 1")


def log_audio_demo(
    db: sqlite3.Connection,
    preview_date: str,
    invoice: str,
    language: str,
    status: str,
    seconds: float,
) -> None:
    """Record a local voice playback attempt."""
    ensure_audio_tables(db)
    with db:
        db.execute(
            "INSERT INTO audio_demo VALUES (datetime('now', 'localtime'), ?, ?, ?, ?, ?)",
            (preview_date, invoice, language, status, seconds),
        )


def get_audio_demo_history(
    db: sqlite3.Connection,
    limit: int = 50,
) -> list[tuple[Any, ...]]:
    """Return recent local voice playback logs, newest first."""
    ensure_audio_tables(db)
    return db.execute(
        "SELECT * FROM audio_demo ORDER BY rowid DESC LIMIT ?",
        (limit,),
    ).fetchall()


def log_phone_test(
    db: sqlite3.Connection,
    invoice: str,
    language: str,
    mode: str,
    state: str,
    reply: str = "",
    sid: str | None = None,
) -> None:
    """Insert a simulated IVR or trial self-test record."""
    ensure_phone_tables(db)
    with db:
        db.execute(
            "INSERT INTO phone_tests(invoice, language, mode, sid, state, reply) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (invoice, language, mode, sid, state, reply),
        )


def get_phone_tests(
    db: sqlite3.Connection,
    limit: int = 60,
) -> list[tuple[Any, ...]]:
    """Return recent IVR practice and trial call logs, newest first."""
    ensure_phone_tables(db)
    return db.execute(
        "SELECT stamp, invoice, mode, state, reply, seconds "
        "FROM phone_tests ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()


def get_last_trial_sid(db: sqlite3.Connection) -> str | None:
    """Return the most recent Twilio Call SID recorded for a trial call, if any."""
    ensure_phone_tables(db)
    row = db.execute(
        "SELECT sid FROM phone_tests WHERE mode = 'Trial' ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return row[0] if row else None


def update_phone_test_status(
    db: sqlite3.Connection,
    sid: str,
    state: str,
    seconds: int | str | None,
) -> None:
    """Update status and call duration for a recorded trial Call SID."""
    ensure_phone_tables(db)
    with db:
        db.execute(
            "UPDATE phone_tests SET state = ?, seconds = ? WHERE sid = ?",
            (state, seconds, sid),
        )


def update_trial_reply(db: sqlite3.Connection, sid: str, reply: str) -> bool:
    """Persist the first keypad response for a matching trial Call SID."""
    ensure_phone_tables(db)
    with db:
        cursor = db.execute(
            "UPDATE phone_tests SET reply = ? "
            "WHERE sid = ? AND mode = 'Trial' AND reply = ''",
            (reply, sid),
        )
        return cursor.rowcount == 1


def insert_model_build(
    db: sqlite3.Connection,
    weights_blob: bytes,
    stats_json: str,
) -> int:
    """Insert a candidate fine-tuned model build and return its version ID."""
    ensure_preference_tables(db)
    with db:
        return db.execute(
            "INSERT INTO builds(weights, stats) VALUES (?, ?)",
            (weights_blob, stats_json),
        ).lastrowid


def list_model_builds(db: sqlite3.Connection) -> list[tuple[int, str]]:
    """Return ``(id, created)`` pairs for saved candidate model versions."""
    ensure_preference_tables(db)
    return db.execute("SELECT id, created FROM builds ORDER BY id DESC").fetchall()


def get_model_build_stats(db: sqlite3.Connection, version: int) -> str:
    """Return the raw JSON evaluation stats for a saved candidate build."""
    ensure_preference_tables(db)
    return db.execute("SELECT stats FROM builds WHERE id = ?", (version,)).fetchone()[0]


def get_model_build_weights(db: sqlite3.Connection, version: int) -> bytes:
    """Return the serialized ``.npz`` weights blob for a saved candidate build."""
    ensure_preference_tables(db)
    return db.execute(
        "SELECT weights FROM builds WHERE id = ?",
        (version,),
    ).fetchone()[0]


def fetch_table_desc(
    db: sqlite3.Connection,
    table_name: str,
    columns: Sequence[str],
) -> list[tuple[Any, ...]]:
    """Fetch selected columns from an optional log table in reverse insertion order."""
    if not table_exists(db, table_name):
        return []
    allowed_tables = {"reminder_log", "audio_demo", "phone_tests", "builds"}
    if table_name not in allowed_tables:
        raise ValueError(f"Unsupported export table: {table_name}")
    field_sql = ", ".join(columns)
    return db.execute(
        f"SELECT {field_sql} FROM {table_name} ORDER BY rowid DESC"
    ).fetchall()
