"""Historical settlement selection and leakage-free chronological splits."""

from __future__ import annotations

from typing import Sequence

from collectiq.core.config import SEQUENCE_LENGTH
from collectiq.utils.formatters import days_between

days = days_between


def select_history(
    rows: Sequence[tuple],
    target: tuple,
    sequence_length: int = SEQUENCE_LENGTH,
) -> list[tuple]:
    """Return up to the last ``sequence_length`` invoices settled before ``target`` issued.

    Each row follows the report schema:
    ``(trader, invoice, issued, original_due, due, amount, paid, paid_on)``.
    """
    candidates = [
        row
        for row in rows
        if row[0] == target[0] and row[5] == row[6] and row[7] < target[2]
    ]
    candidates.sort(key=lambda row: (row[7], row[1]))
    return candidates[-sequence_length:]


def chronological_cuts(rows: Sequence[tuple]) -> list[str]:
    """Return issue-date cutoffs at the 70th and 85th percentiles."""
    return [rows[int(len(rows) * quantile)][2] for quantile in (0.7, 0.85)]


def assign_split_index(
    row: tuple,
    cuts: Sequence[str],
) -> int | None:
    """Return split index (0=train, 1=val, 2=test), or None if outcome leaks."""
    split_index = sum(row[2] >= cut for cut in cuts)
    if split_index < 2 and row[7] >= cuts[split_index]:
        return None
    return split_index
