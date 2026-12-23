"""NumPy LSTM forward inference and optional PyTorch model construction."""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np


def sigmoid(x: np.ndarray) -> np.ndarray:
    """Compute a numerically clipped logistic sigmoid."""
    return 1 / (1 + np.exp(-np.clip(x, -60, 60)))


def lstm_hidden(x: np.ndarray | list, weights: Mapping[str, np.ndarray]) -> np.ndarray:
    """Run a single-layer LSTM forward pass in pure NumPy.

    Follows PyTorch gate ordering: input (``i``), forget (``f``), cell (``g``),
    and output (``o``).
    """
    batch = np.asarray(x)
    hidden_state = np.zeros((len(batch), weights["hh"].shape[1]))
    cell_state = np.zeros((len(batch), weights["hh"].shape[1]))
    for step in batch.transpose(1, 0, 2):
        gates = (
            step @ weights["ih"].T
            + hidden_state @ weights["hh"].T
            + weights["b"]
        )
        i_gate, f_gate, g_gate, o_gate = np.split(gates, 4, axis=1)
        cell_state = sigmoid(f_gate) * cell_state + sigmoid(i_gate) * np.tanh(g_gate)
        hidden_state = sigmoid(o_gate) * np.tanh(cell_state)
    return hidden_state


def infer(x: np.ndarray | list, weights: Mapping[str, np.ndarray]) -> np.ndarray:
    """Predict ``(delay_days, late_probability, first_payment_ratio)`` per sample."""
    outputs = lstm_hidden(x, weights) @ weights["w"].T + weights["a"]
    delay_days = np.logaddexp(0, outputs[:, 0]) * 10
    late_prob = sigmoid(outputs[:, 1])
    first_ratio = 1 - 0.5 * sigmoid(outputs[:, 2])
    return np.column_stack((delay_days, late_prob, first_ratio))


def build_torch_lstm(
    input_size: int = 4,
    hidden_size: int = 20,
    output_size: int = 3,
) -> tuple[Any, Any, Any]:
    """Create the PyTorch LSTM cell, linear head, and container module.

    PyTorch is imported lazily so normal desktop usage stays NumPy-only.
    """
    from torch import nn

    cell = nn.LSTM(input_size, hidden_size, batch_first=True)
    head = nn.Linear(hidden_size, output_size)
    net = nn.ModuleList([cell, head])
    return cell, head, net


def export_torch_weights(cell: Any, head: Any) -> dict[str, np.ndarray]:
    """Extract combined NumPy weights compatible with ``infer``."""
    raw = {
        "ih": cell.weight_ih_l0,
        "hh": cell.weight_hh_l0,
        "b": cell.bias_ih_l0 + cell.bias_hh_l0,
        "w": head.weight,
        "a": head.bias,
    }
    return {key: tensor.detach().numpy() for key, tensor in raw.items()}
