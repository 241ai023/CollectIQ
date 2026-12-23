"""Local user registration and Argon2 password authentication."""

from __future__ import annotations

import sqlite3

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from collectiq.core.config import MIN_PASSWORD_LENGTH
from collectiq.utils.validators import validate_credentials

hasher = PasswordHasher()


def has_users(db: sqlite3.Connection) -> bool:
    """Return True if at least one local user account exists."""
    return db.execute("SELECT 1 FROM users").fetchone() is not None


def register(
    db: sqlite3.Connection,
    name: str,
    password: str,
    actor: str | None = None,
) -> str:
    """Create a local user account.

    The very first account becomes ``Admin``. All subsequent accounts require
    an ``Admin`` actor and receive the ``Executive`` role.
    """
    cleaned_name = validate_credentials(name, password, MIN_PASSWORD_LENGTH)
    with db:
        db.execute("BEGIN IMMEDIATE")
        is_first = not has_users(db)
        if not is_first and actor != "Admin":
            raise PermissionError("Admin access required.")
        role = "Admin" if is_first else "Executive"
        db.execute(
            "INSERT INTO users VALUES (?, ?, ?)",
            (cleaned_name, hasher.hash(password), role),
        )
    return role


def login(db: sqlite3.Connection, name: str, password: str) -> str:
    """Verify user credentials and return the account role on success."""
    row = db.execute(
        "SELECT digest, role FROM users WHERE name = ?",
        (name.strip(),),
    ).fetchone()
    try:
        if row and hasher.verify(row[0], password):
            return row[1]
    except VerifyMismatchError:
        pass
    raise ValueError("Incorrect username or password.")
