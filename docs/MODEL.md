# AI Model Documentation

CollectIQ includes a lightweight **LSTM (Long Short-Term Memory)** payment prediction model that trains in **PyTorch** (optional) and runs **100% offline in pure NumPy** for desktop inference.

## Problem Formulation

For every open invoice of a trader with at least **6 previously settled invoices** (strictly settled before the target invoice's issue date), CollectIQ predicts three outputs:

1. **Settlement delay (`days`):** Expected number of days after the effective due date until the invoice is fully settled.
2. **Late-settlement probability (`0–1`):** Likelihood that full settlement occurs after the effective due date.
3. **First-payment ratio (`0.5–1.0`):** Expected proportion paid in the initial receipt under the synthetic half-or-full payment rule.

> [!IMPORTANT]
> The model estimates **late settlement timing**, **not** credit default or bad-debt write-off probability.

## Input Sequence & Feature Scaling

Each input sample has shape `(6, 4)` — six chronological settled invoices preceding the target invoice's issue date:

| Feature Index | Definition | Scaling |
| --- | --- | --- |
| 0 | Invoice amount (INR) | `amount / 100000` |
| 1 | Signed payment delay (`paid_on - due`, days) | `delay_days / 20` |
| 2 | Late payment indicator (`1.0` if `paid_on > due` else `0.0`) | Binary `{0.0, 1.0}` |
| 3 | Due-date revision length (`due - original_due`, days) | `revision_days / 4` |

## Network Architecture & Weight Storage

- Single-layer **LSTM**: `input_size=4`, `hidden_size=20` (PyTorch gate ordering: `i, f, g, o`).
- Linear output head: `20 → 3`.
- Output activations:
  - Delay: `softplus(z₀) × 10` (via `np.logaddexp(0, z₀) * 10`)
  - Late probability: `sigmoid(z₁)`
  - First-payment ratio: `1 - 0.5 × sigmoid(z₂)`
- Bundled weights file: `src/collectiq/resources/models/model.npz` (keys: `ih (80,4)`, `hh (80,20)`, `b (80,)`, `w (3,20)`, `a (3,)`, all `float32`).
- Loaded safely with `np.load(..., allow_pickle=False)`.

See [architecture/lstm-architecture.md](architecture/lstm-architecture.md) for the diagram and equation summary.

## Training & Chronological Splits

- Reproducible training script: `python -m collectiq.ai.train` (requires optional `torch==2.6.0`).
- Uses the deterministic synthetic ledger (`seed=42`, anchor date `2026-12-22`).
- Chronological issue-date splits at 70th and 85th percentiles:
  - **Train cutoff:** before `2026-10-02` (`312` sequences)
  - **Validation cutoff:** `2026-10-02` to `2026-10-22` (`49` sequences)
  - **Test cutoff:** from `2026-10-23` onward (`98` sequences)
- Leakage guard: any train or validation invoice whose settlement occurred on or after the next split boundary is discarded.
- Optimizer: Adam (`lr=0.025`, 250 epochs), checkpoint selected by lowest validation loss (epoch **188**).

## Recorded Baseline Evaluation (`metrics.json`)

| Model | Delay MAE (days) | Late Accuracy | Brier Score | First-Payment MAE (INR) |
| --- | ---: | ---: | ---: | ---: |
| **LSTM (v0)** | 1.118 | 89.8% | 0.0645 | ₹1,381.00 |
| **Baseline** (mean 6-invoice delay, late rate, full initial payment) | 1.061 | 83.7% | 0.0935 | ₹1,153.06 |

Notice the honest trade-off: on this small synthetic dataset, the LSTM improves **late-settlement classification accuracy** (+6.1 percentage points) and **probability calibration** (lower Brier score: `0.0645` vs `0.0935`), while the simple 6-invoice average baseline achieves slightly lower delay MAE and first-payment MAE.

## Risk Classification Bands

Default configurable thresholds (in `Reports & settings → Preferences`):

- **Low:** `risk <= 30%`
- **Medium:** `30% < risk <= 60%`
- **High:** `risk > 60%`

## In-App Output-Head Retraining & Rollback

Inside `Reports & settings → Model versions`, administrators can fine-tune **only** the delay and late-risk output weights/biases (`w[:2]`, `a[:2]`) using pure NumPy gradient descent (160 epochs, `lr=0.08`, validation checkpointing). Recurrent LSTM weights and the first-payment output head remain fixed because cumulative imported PDFs do not contain individual instalment labels. Candidates are stored as BLOBs in the SQLite `builds` table and are never activated automatically; admins can activate or roll back to **v0** at any time.

## Limitations

- Trained and evaluated exclusively on **synthetic data** for seven traders (`A`–`G`).
- High accuracy on deterministic trader patterns may appear overconfident and does **not** prove real-world generalization.
- Revisions (`due - original_due`) are assumed known at prediction time.
