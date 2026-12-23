"""Offline payment forecasting, risk classification, and portfolio analytics."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any, Sequence

from collectiq.ai import versions
from collectiq.ai.feature_engineering import build_features
from collectiq.ai.lstm_model import infer
from collectiq.ai.preprocessing import select_history
from collectiq.core import settings
from collectiq.core.config import SEQUENCE_LENGTH
from collectiq.utils.formatters import days_between, money

# Backwards-friendly aliases matching historical helper names.
history = select_history
features = build_features
days = days_between


def classify_risk(risk: float, low_cutoff: int, medium_cutoff: int) -> str:
    """Classify late-settlement probability into Low, Medium, or High."""
    if risk <= low_cutoff / 100:
        return "Low"
    if risk <= medium_cutoff / 100:
        return "Medium"
    return "High"


def predict(
    rows: Sequence[tuple],
    db: sqlite3.Connection | None = None,
) -> list[list[Any]]:
    """Predict settlement delay, expected date, first receipt, and late risk."""
    config = settings.prefs(db)
    model_weights = versions.weights(db, config["active"])
    results: list[list[Any]] = []
    for row in rows:
        if row[5] <= row[6]:
            continue
        hist = select_history(rows, row, sequence_length=SEQUENCE_LENGTH)
        if len(hist) < SEQUENCE_LENGTH:
            results.append(
                [row[1], "Insufficient history"]
                + ["—"] * 5
                + [f"{len(hist)}/{SEQUENCE_LENGTH} settled"]
            )
            continue
        delay, risk, ratio = infer([build_features(hist)], model_weights)[0]
        settlement_date = date.fromisoformat(row[4]) + timedelta(days=round(delay))
        band = classify_risk(float(risk), config["low"], config["medium"])
        first_amount = min(row[5] - row[6], round(row[5] * ratio))
        late_count = sum(item[7] > item[4] for item in hist)
        mean_delay = sum(days_between(item[7], item[4]) for item in hist) / SEQUENCE_LENGTH
        results.append(
            [
                row[1],
                f"{delay:.1f}",
                str(settlement_date),
                f"₹{first_amount:,}" if not row[6] else "Already paid part",
                f"{risk:.1%}",
                band,
                f"{late_count}/{SEQUENCE_LENGTH} late",
                f"{mean_delay:.1f} days",
            ]
        )
    return results


def compute_ageing(rows: Sequence[tuple], today: date) -> list[int]:
    """Aggregate remaining balances across the five overdue ageing bands."""
    totals = [0] * 5
    for _, _, _, _, due, total, paid, _ in rows:
        overdue_days = (today - date.fromisoformat(due)).days
        bucket = sum(overdue_days >= threshold for threshold in (0, 31, 61, 91))
        totals[bucket] += total - paid
    return totals


def compute_portfolio(
    rows: Sequence[tuple],
    results: Sequence[Sequence[Any]],
    start: date,
) -> tuple[list[tuple[Any, ...]], list[int], list[int]]:
    """Build sorted collection priority queue, 30-day cash buckets, and ageing."""
    forecasts = {item[0]: item for item in results}
    priority_queue: list[tuple[Any, ...]] = []
    cash_buckets = [0] * 4
    for trader, inv, _, _, due, total, paid, _ in rows:
        balance = total - paid
        if balance <= 0:
            continue
        forecast_row = forecasts[inv]
        priority_score: float | None = None
        if forecast_row[4] != "—":
            priority_score = balance * float(forecast_row[4][:-1]) / 100
            offset = (date.fromisoformat(forecast_row[2]) - start).days
            if 0 <= offset < 30:
                cash_buckets[min(offset // 7, 3)] += balance
        priority_queue.append(
            (
                trader,
                inv,
                money(balance),
                due,
                forecast_row[2],
                forecast_row[4],
                forecast_row[5] if priority_score is not None else "Unrated",
                priority_score,
            )
        )
    priority_queue.sort(key=lambda item: -item[-1] if item[-1] is not None else 1)
    return priority_queue, cash_buckets, compute_ageing(rows, start)


def compute_trader_stats(rows: Sequence[tuple]) -> list[list[Any]]:
    """Summarize historical settlement delays and open exposure per trader."""
    summary: list[list[Any]] = []
    for trader in sorted({row[0] for row in rows}):
        settled = [row for row in rows if row[0] == trader and row[5] == row[6]]
        delays = [max(0, days_between(row[7], row[4])) for row in settled]
        outstanding = sum(row[5] - row[6] for row in rows if row[0] == trader)
        summary.append(
            [
                trader,
                len(settled),
                sum(delay > 0 for delay in delays),
                f"{sum(delays) / len(settled):.2f}" if settled else "—",
                max(delays, default="—"),
                sum(row[3] != row[4] for row in settled),
                f"₹{outstanding:,}",
            ]
        )
    return summary
