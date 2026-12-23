"""Shared currency, date, percentage, and export formatting helpers."""

from __future__ import annotations

from datetime import date
from typing import Any


def money(amount: int | float) -> str:
    """Format a numeric rupee value using Indian digit grouping (e.g. ``₹3,60,000``)."""
    rounded = round(amount)
    negative = rounded < 0
    digits = str(abs(rounded))
    groups = [digits[-3:]]
    digits = digits[:-3]
    while digits:
        groups.insert(0, digits[-2:])
        digits = digits[:-2]
    prefix = "-₹" if negative else "₹"
    return prefix + ",".join(groups)


def parse_inr(value: Any) -> Any:
    """Convert a rupee-formatted string such as ``₹49,776`` back to an integer."""
    if isinstance(value, str) and value.startswith("₹"):
        return int(value[1:].replace(",", ""))
    return value


def days_between(later_iso: str, earlier_iso: str) -> int:
    """Return the signed day difference ``later_iso - earlier_iso``."""
    return (date.fromisoformat(later_iso) - date.fromisoformat(earlier_iso)).days


def format_pdf_value(value: Any) -> str:
    """Convert a table cell value into Helvetica-safe PDF text."""
    if isinstance(value, float):
        return str(round(value, 4))
    text = str(value if value is not None else "-")
    return text.replace("தமிழ்", "Tamil").replace("हिन्दी", "Hindi")
