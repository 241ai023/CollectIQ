"""Model weight loading, NumPy output-head retraining, and version persistence."""

from __future__ import annotations

import io
import json
import sqlite3
from typing import Any

import numpy as np

from collectiq.ai.evaluation import score_predictions
from collectiq.ai.feature_engineering import build_split_sequences
from collectiq.ai.lstm_model import infer, lstm_hidden, sigmoid
from collectiq.ai.preprocessing import chronological_cuts
from collectiq.core.paths import get_model_path
from collectiq.database import ledger


def weights(db: sqlite3.Connection | None, version: int) -> dict[str, np.ndarray]:
    """Load model weights for ``version`` (0 = bundled baseline ``model.npz``)."""
    if version:
        source: Any = io.BytesIO(ledger.get_model_build_weights(db, version))
    else:
        source = get_model_path()
    with np.load(source, allow_pickle=False) as archive:
        return {key: archive[key].astype(float) for key in archive.files}


def train(
    rows: list[tuple],
    model_weights: dict[str, np.ndarray],
    source: int,
) -> tuple[bytes, dict[str, Any]]:
    """Fine-tune delay and late-risk output heads on fixed LSTM representations.

    Uses pure NumPy gradient descent with chronological splits and validation
    checkpoint selection. The recurrent LSTM weights and first-payment head
    remain unchanged because imported PDFs lack instalment-level labels.
    """
    settled = sorted([row for row in rows if row[5] == row[6]], key=lambda row: row[2])
    if len(settled) < 40:
        raise ValueError("Import more settled invoices, for example samples/6-month.pdf.")
    cuts = chronological_cuts(settled)
    groups = build_split_sequences(settled, cuts)
    counts = [len(group) for group in groups]
    if min(counts) < 5:
        raise ValueError("Too few usable sequences in one period. Import longer history.")
    (x_train, y_train), (x_val, y_val), (x_test, y_test) = [
        tuple(map(np.asarray, zip(*group))) for group in groups
    ]
    if len(set(y_train[:, 1])) < 2:
        raise ValueError("Training needs both on-time and late payments.")

    updated_weights = {key: value.copy() for key, value in model_weights.items()}
    before = score_predictions(infer(x_test, updated_weights), y_test)

    def design(samples: np.ndarray) -> np.ndarray:
        return np.column_stack((lstm_hidden(samples, updated_weights), np.ones(len(samples))))

    h_train = design(x_train)
    h_val = design(x_val)
    head_params = np.column_stack((updated_weights["w"][:2], updated_weights["a"][:2]))
    best_loss = float("inf")
    best_params = head_params.copy()
    best_epoch = 0
    for epoch in range(1, 161):
        logits = h_train @ head_params.T
        grad = np.column_stack(
            (
                (np.logaddexp(0, logits[:, 0]) - y_train[:, 0] / 10) * sigmoid(logits[:, 0]),
                sigmoid(logits[:, 1]) - y_train[:, 1],
            )
        )
        head_params -= 0.08 * (grad.T @ h_train) / len(y_train)
        val_delay, val_risk = (h_val @ head_params.T).T
        loss = np.mean(
            (np.logaddexp(0, val_delay) - y_val[:, 0] / 10) ** 2
            + (sigmoid(val_risk) - y_val[:, 1]) ** 2
        )
        if loss < best_loss:
            best_loss = float(loss)
            best_params = head_params.copy()
            best_epoch = epoch

    updated_weights["w"][:2] = best_params[:, :-1]
    updated_weights["a"][:2] = best_params[:, -1]
    after = score_predictions(infer(x_test, updated_weights), y_test)

    buffer = io.BytesIO()
    np.savez(buffer, **updated_weights)
    stats = {
        "source": source,
        "counts": counts,
        "before": before,
        "after": after,
        "epoch": best_epoch,
        "cuts": cuts,
    }
    return buffer.getvalue(), stats


def record(db: sqlite3.Connection, result: tuple[bytes, dict[str, Any]]) -> int:
    """Save a candidate model build into the local database and return its version ID."""
    blob, stats = result
    return ledger.insert_model_build(db, blob, json.dumps(stats))
