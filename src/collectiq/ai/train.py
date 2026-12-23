"""Optional PyTorch training script to reproduce baseline ``model.npz`` and ``metrics.json``.

Requires PyTorch (CPU build is sufficient) and is intentionally separate from
normal application execution, which uses pure NumPy inference.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import numpy as np

from collectiq.ai.evaluation import compute_full_metrics
from collectiq.ai.feature_engineering import build_split_sequences
from collectiq.ai.lstm_model import build_torch_lstm, export_torch_weights, infer
from collectiq.ai.preprocessing import chronological_cuts
from collectiq.core.config import DEMO_DATE, DEMO_SEED
from collectiq.core.paths import get_metrics_path, get_model_path
from collectiq.database import connection, ledger


def train_baseline(
    model_output: Path | None = None,
    metrics_output: Path | None = None,
) -> dict[str, Any]:
    """Train the 20-unit PyTorch LSTM on the deterministic synthetic ledger."""
    import torch
    from torch import nn

    torch.manual_seed(DEMO_SEED)
    torch.set_num_threads(1)

    db = connection.connect(":memory:")
    try:
        ledger.seed(db, DEMO_DATE)
        rows = db.execute(
            """
            SELECT substr(trader, -1), id, issued, original_due, due,
                   amount, amount - remaining, settled
            FROM balances
            WHERE remaining = 0
            ORDER BY issued, id
            """
        ).fetchall()
        first_payments = dict(
            db.execute("SELECT invoice, amount FROM payments ORDER BY paid_on DESC")
        )
    finally:
        db.close()

    # Split by issue date and discard labels not observed before the next period.
    cuts = chronological_cuts(rows)
    groups = build_split_sequences(rows, cuts, first_payments=first_payments)

    def to_tensors(data: list) -> list[torch.Tensor]:
        return [torch.tensor(values, dtype=torch.float32) for values in zip(*data)]

    x_train, y_train = to_tensors(groups[0])
    x_val, y_val = to_tensors(groups[1])
    x_test, y_test = to_tensors(groups[2])

    cell, head, net = build_torch_lstm(input_size=4, hidden_size=20, output_size=3)
    optimizer = torch.optim.Adam(net.parameters(), lr=0.025)

    def compute_loss(x_batch: torch.Tensor, y_batch: torch.Tensor) -> torch.Tensor:
        logits = head(cell(x_batch)[0][:, -1])
        delay_loss = ((nn.functional.softplus(logits[:, 0]) - y_batch[:, 0] / 10) ** 2).mean()
        late_loss = nn.functional.binary_cross_entropy_with_logits(logits[:, 1], y_batch[:, 1])
        first_loss = nn.functional.binary_cross_entropy_with_logits(
            logits[:, 2], 2 * (1 - y_batch[:, 2])
        )
        return delay_loss + late_loss + first_loss

    best_loss = float("inf")
    best_state = copy.deepcopy(net.state_dict())
    chosen_epoch = 1
    for epoch in range(250):
        optimizer.zero_grad()
        compute_loss(x_train, y_train).backward()
        optimizer.step()
        with torch.no_grad():
            val_loss = compute_loss(x_val, y_val).item()
            if val_loss < best_loss:
                best_loss = val_loss
                best_state = copy.deepcopy(net.state_dict())
                chosen_epoch = epoch + 1

    net.load_state_dict(best_state)
    weights = export_torch_weights(cell, head)
    predictions = infer(x_test.numpy(), weights)
    with torch.no_grad():
        logits = head(cell(x_test)[0][:, -1])
        reference = torch.stack(
            [
                10 * nn.functional.softplus(logits[:, 0]),
                logits[:, 1].sigmoid(),
                1 - 0.5 * logits[:, 2].sigmoid(),
            ],
            dim=1,
        )
        np.testing.assert_allclose(predictions, reference.numpy(), atol=1e-4)

    baseline_pred = np.column_stack(
        [
            x_test[:, :, 1].mean(1).numpy() * 20,
            x_test[:, :, 2].mean(1).numpy(),
            np.ones(len(x_test)),
        ]
    )
    target_array = y_test.numpy()
    report = {
        "counts": [len(group) for group in groups],
        "cuts": cuts,
        "epoch": chosen_epoch,
        "lstm": compute_full_metrics(predictions, target_array),
        "baseline": compute_full_metrics(baseline_pred, target_array),
    }

    np.savez(model_output or get_model_path(), **weights)
    (metrics_output or get_metrics_path()).write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    print(train_baseline())
