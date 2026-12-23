"""Centralized SQLite table and view definitions preserving v0.8–RC1 schema."""

from __future__ import annotations

import sqlite3

REQUIRED_BACKUP_TABLES: tuple[str, ...] = (
    "users",
    "report_rows",
    "invoices",
    "payments",
    "traders",
    "builds",
    "preferences",
)


def initialize_core_schema(db: sqlite3.Connection) -> None:
    """Create core account, demo trader, invoice, payment, and balance view objects."""
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users(
            name TEXT PRIMARY KEY COLLATE NOCASE,
            digest TEXT,
            role TEXT
        );
        CREATE TABLE IF NOT EXISTS traders(
            name TEXT PRIMARY KEY,
            language TEXT
        );
        CREATE TABLE IF NOT EXISTS invoices(
            id TEXT PRIMARY KEY,
            trader TEXT REFERENCES traders,
            issued TEXT,
            original_due TEXT,
            due TEXT,
            amount INTEGER CHECK(amount>0)
        );
        CREATE TABLE IF NOT EXISTS payments(
            invoice TEXT REFERENCES invoices,
            paid_on TEXT,
            amount INTEGER CHECK(amount>0),
            PRIMARY KEY(invoice, paid_on)
        );
        CREATE VIEW IF NOT EXISTS balances AS
            SELECT i.*,
                   i.amount - coalesce(sum(p.amount), 0) AS remaining,
                   max(p.paid_on) AS settled
            FROM invoices i
            LEFT JOIN payments p ON i.id = p.invoice
            GROUP BY i.id;
        """
    )


def ensure_report_tables(db: sqlite3.Connection) -> None:
    """Ensure the imported PDF invoice table exists."""
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS report_rows(
            trader TEXT,
            invoice TEXT PRIMARY KEY,
            issued TEXT,
            original TEXT,
            due TEXT,
            amount INTEGER,
            paid INTEGER,
            paid_on TEXT
        )
        """
    )


def ensure_alert_tables(db: sqlite3.Connection) -> None:
    """Ensure the smart reminder log table exists."""
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS reminder_log(
            invoice TEXT,
            due TEXT,
            kind TEXT,
            balance INTEGER,
            band TEXT,
            created TEXT,
            seen INTEGER DEFAULT 0,
            shown INTEGER DEFAULT 0,
            UNIQUE(invoice, due, kind)
        )
        """
    )


def ensure_preference_tables(db: sqlite3.Connection) -> None:
    """Ensure the shared preferences and model version build tables exist."""
    db.execute("CREATE TABLE IF NOT EXISTS preferences(k TEXT PRIMARY KEY, v TEXT)")
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS builds(
            id INTEGER PRIMARY KEY,
            created TEXT DEFAULT CURRENT_TIMESTAMP,
            weights BLOB,
            stats TEXT
        )
        """
    )


def ensure_audio_tables(db: sqlite3.Connection) -> None:
    """Ensure the local voice playback history table exists."""
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS audio_demo(
            played TEXT,
            preview_date TEXT,
            invoice TEXT,
            language TEXT,
            status TEXT,
            seconds REAL
        )
        """
    )


def ensure_phone_tables(db: sqlite3.Connection) -> None:
    """Ensure the IVR practice and optional trial call history table exists."""
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS phone_tests(
            id INTEGER PRIMARY KEY,
            stamp TEXT DEFAULT CURRENT_TIMESTAMP,
            invoice TEXT,
            language TEXT,
            mode TEXT,
            sid TEXT UNIQUE,
            state TEXT,
            reply TEXT DEFAULT '',
            seconds INTEGER
        )
        """
    )


def table_exists(db: sqlite3.Connection, table_name: str) -> bool:
    """Return True if the specified SQLite table exists in the database."""
    return (
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,),
        ).fetchone()
        is not None
    )


def get_table_columns(db: sqlite3.Connection, table_name: str) -> list[str]:
    """Return column names for a table in definition order."""
    return [row[1] for row in db.execute(f"PRAGMA table_info({table_name})")]
