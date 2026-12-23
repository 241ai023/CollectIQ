"""Model evaluation metrics and comparison table helpers."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np

from collectiq.core.paths import get_metrics_path
from collectiq.database import ledger


def score_predictions(predictions: np.ndarray, targets: np.ndarray) -> list[float]:
    """Return ``[delay_mae_days, late_accuracy, brier]`` rounded to 4 decimals."""
    return [
        round(float(metric), 4)
        for metric in (
            np.mean(np.abs(predictions[:, 0] - targets[:, 0])),
            np.mean((predictions[:, 1] >= 0.5) == targets[:, 1]),
            np.mean((predictions[:, 1] - targets[:, 1]) ** 2),
        )
    ]


def compute_full_metrics(predictions: np.ndarray, targets: np.ndarray) -> dict[str, float]:
    """Compute delay MAE, late accuracy, Brier score, and first-payment MAE (INR)."""
    delay_pred, risk_pred, ratio_pred = predictions.T
    delay_true, late_true, ratio_true, amounts = targets.T
    return {
        "delay_mae_days": round(float(np.abs(delay_pred - delay_true).mean()), 3),
        "late_accuracy": round(float(((risk_pred >= 0.5) == late_true).mean()), 3),
        "brier": round(float(((risk_pred - late_true) ** 2).mean()), 4),
        "first_payment_mae_inr": round(
            float((np.abs(ratio_pred - ratio_true) * amounts).mean()), 2
        ),
    }


def load_reference_metrics(path: Path | None = None) -> dict[str, Any]:
    """Load the bundled synthetic baseline evaluation metrics JSON."""
    metrics_file = path or get_metrics_path()
    return json.loads(metrics_file.read_text(encoding="utf-8"))


def build_comparison_rows(
    db: sqlite3.Connection,
    metrics_path: Path | None = None,
) -> list[tuple[Any, ...]]:
    """Build evaluation rows comparing the baseline model and saved candidate builds."""
    reference = load_reference_metrics(metrics_path)
    lstm = reference["lstm"]
    rows: list[tuple[Any, ...]] = [
        ("Original v0", lstm["delay_mae_days"], lstm["late_accuracy"], lstm["brier"])
    ]
    for build_id, raw_stats in ledger.fetch_table_desc(db, "builds", ("id", "stats")):
        stats = json.loads(raw_stats)
        rows.extend(
            [
                (f"v{stats['source']} before v{build_id}", *stats["before"]),
                (f"v{build_id} candidate", *stats["after"]),
            ]
        )
    return rows
