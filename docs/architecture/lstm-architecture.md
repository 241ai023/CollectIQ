# LSTM Model Architecture

CollectIQ uses a compact single-layer **LSTM** (4 inputs, 20 hidden units, 3 outputs) designed to run offline with NumPy while keeping PyTorch strictly optional for training.

```mermaid
flowchart LR
    Seq["Input Sequence<br/>6 settled invoices × 4 features<br/>[amount/1e5, delay/20, is_late, revision/4]"]
    LSTM["Single-Layer LSTM<br/>Hidden size: 20<br/>Gates: i, f, g, o<br/>ih: (80,4), hh: (80,20), b: (80,)"]
    H["Final Hidden State<br/>h₆ ∈ ℝ²⁰"]
    Head["Linear Head<br/>w: (3,20), a: (3,)"]
    D["Output 0: Delay (days)<br/>softplus(z₀) × 10"]
    R["Output 1: Late Risk (0–1)<br/>sigmoid(z₁)"]
    F["Output 2: First-Payment Ratio<br/>1 − 0.5 × sigmoid(z₂)"]

    Seq --> LSTM --> H --> Head
    Head --> D
    Head --> R
    Head --> F
```

## Exact Gate Equations (`ai/lstm_model.py`)

For each timestep $x_t \in \mathbb{R}^4$ ($t = 1, \dots, 6$), starting from $h_0 = c_0 = \mathbf{0} \in \mathbb{R}^{20}$:

$$
[i_t, f_t, g_t, o_t] = x_t W_{ih}^\top + h_{t-1} W_{hh}^\top + b
$$

$$
c_t = \sigma(f_t) \odot c_{t-1} + \sigma(i_t) \odot \tanh(g_t)
$$

$$
h_t = \sigma(o_t) \odot \tanh(c_t)
$$

The sigmoid activation clips inputs to `[-60, 60]` for numerical stability. The combined bias vector `b = bias_ih_l0 + bias_hh_l0` is exported from PyTorch into `model.npz` and matches PyTorch's forward pass within `atol=1e-4`.

## Output-Head Fine-Tuning (`ai/versions.py`)

During in-app retraining (Admin only), `W_ih`, `W_hh`, `b`, and row 2 of `(w, a)` remain frozen. Only rows 0 and 1 (delay and late-risk) are updated via pure NumPy gradient descent using:
- Learning rate: `0.08`
- Maximum epochs: `160`
- Best checkpoint selected by validation loss across chronological 70% / 15% / 15% splits.
