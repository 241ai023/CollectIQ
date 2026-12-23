"""Shared validation helpers for accounts, reports, thresholds, and exports."""

from __future__ import annotations

import re
from datetime import date
from typing import Any, Iterable, Sequence

from collectiq.core.config import MIN_PASSWORD_LENGTH

_FORMULA_PREFIXES = ("=", "+", "@", "-")


def validate_credentials(
    name: str,
    password: str,
    min_length: int = MIN_PASSWORD_LENGTH,
) -> str:
    """Validate a username and password and return the stripped username."""
    cleaned = name.strip()
    if not cleaned or len(password) < min_length:
        raise ValueError(
            f"Enter a username and at least {min_length} password characters."
        )
    return cleaned


def validate_risk_thresholds(low: int, medium: int) -> None:
    """Ensure the low-risk cutoff sits strictly below the medium-risk cutoff."""
    if not (1 <= low < medium <= 99):
        raise ValueError("Low threshold must be below medium.")


def is_valid_trader_invoice(trader: str, invoice_id: str) -> bool:
    """Return True if trader code is A-G and invoice matches ``<Trader>-NNN``."""
    return bool(
        re.fullmatch(r"[A-G]", trader)
        and re.fullmatch(rf"{trader}-[0-9]{{3}}", invoice_id)
    )


def validate_invoice_rows(
    rows: Iterable[Sequence[str]],
    today: date | None = None,
) -> list[tuple[str, str, str, str, str, int, int, str]]:
    """Validate imported report rows and deduplicate exact matches.

    Raises ``ValueError`` with the offending 1-based row number on invalid data
    or conflicting duplicate invoice IDs.
    """
    reference_day = today or date.today()
    deduplicated: dict[str, tuple[str, str, str, str, str, int, int, str]] = {}
    for index, row in enumerate(rows, 1):
        try:
            trader, key, issued, original, due, amount, paid, when = (
                str(cell).strip() for cell in row
            )
            if not is_valid_trader_invoice(trader, key):
                raise ValueError("Expected trader A–G and matching invoice like A-100")
            start, old_due, end_due = map(date.fromisoformat, (issued, original, due))
            if min(old_due, end_due) < start:
                raise ValueError("Due date precedes issue")
            total, payment = int(amount), int(paid)
            if not 0 <= payment <= total <= 10**12 or total == 0:
                raise ValueError("Check amounts")
            if payment:
                if not start <= date.fromisoformat(when) <= reference_day:
                    raise ValueError("Check payment date")
            elif when != "-" or start > reference_day:
                raise ValueError("Check issue date or use - for unpaid")
            record = (
                trader,
                key,
                start.isoformat(),
                old_due.isoformat(),
                end_due.isoformat(),
                total,
                payment,
                when,
            )
            if key in deduplicated and deduplicated[key] != record:
                raise ValueError("Conflicting invoice " + key)
            deduplicated[key] = record
        except ValueError as exc:
            raise ValueError(f"Row {index} • {exc}") from exc
    return list(deduplicated.values())


def validate_twilio_settings(values: Sequence[str]) -> list[str]:
    """Validate optional Twilio trial environment variables."""
    if len(values) != 5:
        raise ValueError("Check CIQ settings in docs/TELEPHONY.md")
    sid, token, src, dst, url = values
    valid = (
        re.fullmatch(r"AC[0-9a-fA-F]{32}", sid)
        and token
        and re.fullmatch(r"\+[1-9]\d{7,14}", src)
        and not src.startswith("+91")
        and re.fullmatch(r"\+91[6-9]\d{9}", dst)
        and re.fullmatch(r"https://[a-zA-Z0-9.-]+/ivr", url)
    )
    if not valid:
        raise ValueError("Check CIQ settings in docs/TELEPHONY.md")
    return list(values)


def sanitize_spreadsheet_cell(value: Any) -> Any:
    """Prefix potential spreadsheet formula strings to prevent CSV/XLSX injection."""
    if (
        isinstance(value, str)
        and value.lstrip().startswith(_FORMULA_PREFIXES)
        and value != "-"
    ):
        return "'" + value
    return value
