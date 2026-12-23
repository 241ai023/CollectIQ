"""Sequence feature extraction for the CollectIQ LSTM model."""

from __future__ import annotations

from typing import Mapping, Sequence

from collectiq.ai.preprocessing import assign_split_index, select_history
from collectiq.core.config import SEQUENCE_LENGTH
from collectiq.utils.formatters import days_between


def build_features(history_rows: Sequence[tuple]) -> list[list[float]]:
    """Convert settled history rows into normalized 4-feature timesteps.

    Features per settled invoice:
    1. Invoice amount scaled by 100,000 INR.
    2. Signed delay (``paid_on - due``) in days scaled by 20.
    3. Late indicator (1.0 if ``paid_on > due`` else 0.0).
    4. Due-date revision length (``due - original_due``) in days scaled by 4.
    """
    return [
        [
            row[5] / 100_000,
            days_between(row[7], row[4]) / 20,
            float(row[7] > row[4]),
            days_between(row[4], row[3]) / 4,
        ]
        for row in history_rows
    ]


def build_split_sequences(
    rows: Sequence[tuple],
    cuts: Sequence[str],
    sequence_length: int = SEQUENCE_LENGTH,
    first_payments: Mapping[str, int] | None = None,
) -> list[list[tuple[list[list[float]], list[float]]]]:
    """Group leakage-free ``(features, target)`` pairs into train, val, and test sets.

    When ``first_payments`` is supplied, targets contain four elements for full
    PyTorch training: ``[delay_days, is_late, first_ratio, amount]``.
    Otherwise targets contain two elements for NumPy output-head retraining:
    ``[max(0, delay_days), int(is_late)]``.
    """
    groups: list[list[tuple[list[list[float]], list[float]]]] = [[], [], []]
    for row in rows:
        split_index = assign_split_index(row, cuts)
        if split_index is None:
            continue
        past = select_history(rows, row, sequence_length=sequence_length)
        if len(past) != sequence_length:
            continue
        delay = days_between(row[7], row[4])
        if first_payments is not None:
            target = [
                delay,
                float(row[7] > row[4]),
                first_payments[row[1]] / row[5],
                row[5],
            ]
        else:
            target = [max(0, delay), int(row[7] > row[4])]
        groups[split_index].append((build_features(past), target))
    return groups
