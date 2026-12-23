<div align="center">

<img src="src/collectiq/resources/icons/CollectIQ.ico" alt="CollectIQ Logo" width="76" height="76" />

# CollectIQ

**AI-Based Debtor Payment Prediction and Proactive Collection System**

*Predict Payments. Prioritize Collections. Improve Cash Flow.*

![Version](https://img.shields.io/badge/version-v1.0.0--rc.1-00796e)
![Tests](https://github.com/241ai023/CollectIQ/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/UI-PySide6-41cd52?logo=qt&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite-003b57?logo=sqlite&logoColor=white)
![ML](https://img.shields.io/badge/Inference-NumPy%20LSTM-013243?logo=numpy&logoColor=white)
![Training](https://img.shields.io/badge/Training-PyTorch%20(optional)-ee4c2c?logo=pytorch&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078d4?logo=windows&logoColor=white)

**Author:** Shafan Z. · **Repository:** [github.com/241ai023/CollectIQ](https://github.com/241ai023/CollectIQ)

</div>

---

## Project Overview

**CollectIQ** is a local-first Windows desktop application designed to help credit and accounts-receivable teams predict **when** debtors are likely to settle open invoices, **prioritize** follow-ups by late-payment risk and balance exposure, and trigger **proactive multilingual reminders** — all without relying on cloud servers or paid APIs.

> [!NOTE]
> CollectIQ v1.0 RC1 is an **academic release candidate** using **synthetic demonstration data** (traders `A`–`G`). Live Twilio telephone calling remains **unverified** and is strictly optional and disabled by default.

---

## Dashboard Screenshots

*Preview captured from the earlier v0.9 theme release (`docs/screenshots/`).*

| Light Mode | Dark Mode |
| --- | --- |
| ![CollectIQ Dashboard - Light Mode](docs/screenshots/dashboard-light.png) | ![CollectIQ Dashboard - Dark Mode](docs/screenshots/dashboard-dark.png) |

---

## Problem Statement

Traditional accounts-receivable tracking often relies on static overdue ageing spreadsheets. Finance teams typically act only **after** an invoice passes its due date, spending equal effort on reliable and chronically late payers while lacking visibility into near-term cash flow.

## Proposed Solution

CollectIQ combines structured PDF invoice ingestion, sequence-based **LSTM payment forecasting**, interactive ageing and 30-day cash-flow dashboards, deduplicated **smart reminder alerts**, and **offline multilingual voice previews** inside a single modular Windows desktop application.

---

## Key Features

- **Role-Based Local Access:** Argon2id password hashing with `Admin` and `Executive` roles stored locally in SQLite.
- **Digital & Scanned PDF Import:** Extracts invoice tables via `pdfplumber` with optional **Tesseract OCR** fallback, editable review table, validation rules, ageing preview, and atomic duplicate-safe saving.
- **Offline LSTM Payment Forecasting:** Predicts settlement delay, expected final settlement date, estimated first-payment amount, late-settlement probability, and configurable risk bands (`Low` / `Medium` / `High`) using pure **NumPy** (no PyTorch needed at runtime).
- **Model Retraining & Rollback:** Administrators can fine-tune delay and late-risk output heads on saved settlements, inspect chronological holdout metrics, activate candidates, or roll back to baseline `v0`.
- **Interactive Collections Dashboard:** KPI cards, hoverable/click-to-filter overdue ageing and 30-day settlement bar charts, searchable priority table, and persistent Light/Dark themes.
- **Smart Alerts & Scheduling:** Stage-based reminders (`Critical overdue` through `High risk`), deduplicated `reminder_log`, periodic popup checks, and optional Windows Task Scheduler script.
- **Multilingual Voice Studio & IVR Practice:** Generates scripts in **English**, **தமிழ் (Tamil)**, and **हिन्दी (Hindi)**; plays bundled WAV clips, offline **eSpeak NG** speech, **Windows SAPI** voices (with automatic offline fallback), or local user recordings; includes offline IVR keypad simulation.
- **Optional Guarded Telephony Self-Test:** Trial-only Twilio integration that blocks non-trial accounts, sends no invoice details, caps duration to 60 seconds, and validates webhook signatures.
- **Multi-Format Reports & Backups:** Exports 9 report sections to **Excel (`.xlsx`)** and **PDF (`.pdf`)** or single sections to **CSV (`.csv`)** with formula-injection protection, plus integrity-checked SQLite backup and restore.
- **Windows Packaging:** Includes `Start.bat`, `Install.bat`, `Build-Windows.bat`, PyInstaller one-folder bundling (`--audio` and `--verify` modes), and an Inno Setup installer script.

---

## Technology Stack

| Category | Technologies |
| --- | --- |
| Core & GUI | Python 3.12, PySide6 (`PySide6-Essentials`) |
| Security & Storage | Argon2 (`argon2-cffi`), SQLite 3 |
| AI / ML | NumPy (offline inference & head retraining), PyTorch (optional training), LSTM |
| Document Parsing | `pdfplumber`, `pypdfium2`, Tesseract OCR (optional external binary) |
| Reporting | ReportLab (PDF), OpenPyXL (Excel), CSV |
| Voice & Telephony | Windows SAPI (`pywin32`), `espeakng-loader` (eSpeak NG), Twilio Trial + Flask + Waitress (optional) |
| Packaging & Deployment | PyInstaller, Inno Setup 6, PowerShell Task Scheduler |

---

## System Architecture

```mermaid
flowchart TB
    Entry["Entry Points<br/>__main__.py / launcher.py / main.py"]
    UI["UI Layer (PySide6)<br/>dashboard, insights, inbox, voice_ui,<br/>call_ui, reports, center, design"]
    Services["Services Layer<br/>importer, alerts, scheduler,<br/>voice, phone, exports"]
    AI["AI / ML Layer<br/>preprocessing, feature_engineering,<br/>lstm_model, forecast, evaluation, versions, train"]
    Core["Core Layer<br/>config, paths, authentication, settings"]
    DB["Database Layer (SQLite)<br/>connection, schema, ledger, backup"]
    Utils["Utils Layer<br/>validators, formatters, logger"]
    Res["Bundled Resources<br/>model.npz, metrics.json, icon,<br/>demo_audio, samples"]

    Entry --> UI
    Entry --> Services
    UI --> Services
    UI --> AI
    UI --> Core
    UI --> DB
    UI --> Utils
    Services --> AI
    Services --> DB
    Services --> Core
    Services --> Utils
    AI --> DB
    AI --> Core
    Core --> DB
    Core --> Res
```

### Data Flow

```mermaid
flowchart LR
    PDF["Debtor PDF<br/>(digital or scan)"] --> Import["services/importer.py<br/>pdfplumber / OCR"]
    Import --> DB[("SQLite<br/>report_rows")]
    DB --> AI["ai/forecast.py<br/>6-invoice LSTM"]
    AI --> Dash["ui/dashboard.py<br/>KPIs & priority"]
    AI --> Alerts["services/alerts.py<br/>Smart alerts"]
    Alerts --> Voice["services/voice.py<br/>SAPI / eSpeak / WAV"]
    DB --> Export["services/exports.py<br/>XLSX / PDF / CSV"]
    AI --> Export
```

Detailed diagrams: [System Architecture](docs/architecture/system-architecture.md) · [Database Schema](docs/architecture/database-schema.md) · [Data Flow](docs/architecture/data-flow.md) · [LSTM Architecture](docs/architecture/lstm-architecture.md).

---

## AI Model Architecture

```mermaid
flowchart LR
    X["Input Sequence<br/>(6 invoices × 4 features)"] --> L["LSTM Layer<br/>hidden_size = 20"]
    L --> H["Linear Head<br/>20 → 3"]
    H --> D["Delay (days)<br/>softplus(z₀) × 10"]
    H --> P["Late Risk (0–1)<br/>sigmoid(z₁)"]
    H --> F["First-Payment Ratio<br/>1 − 0.5 × sigmoid(z₂)"]
```

- **Sequence features (per settled invoice):** `amount / 100000`, `signed_delay / 20`, `is_late`, `due_revision_days / 4`.
- **Weights file:** `src/collectiq/resources/models/model.npz` (float32 NumPy archive loaded with `allow_pickle=False`).
- **Leakage prevention:** Uses only six invoices settled strictly before the target invoice's issue date; discards train/val labels settled on or after the next split cutoff.

See [docs/MODEL.md](docs/MODEL.md) for equations, fine-tuning details, and limitations.

---

## Dataset Description

The bundled dataset is **100% synthetic** (generated deterministically with `seed=42`, anchor date **22 December 2026**) representing seven fictional traders (`A`–`G`) with distinct payment habits (on-time, occasional delay, chronically late, due-date revisions, and partial payments).

- `src/collectiq/resources/samples/1-month.pdf` — 7 invoices
- `src/collectiq/resources/samples/3-month.pdf` — 238 invoices
- `src/collectiq/resources/samples/6-month.pdf` — 637 invoices (630 historical settled + 7 open, **₹3,60,000** outstanding)
- `src/collectiq/resources/samples/scan.pdf` — image-only version of `1-month.pdf` for OCR testing

Expected demonstration results on **22 December 2026** after importing `6-month.pdf`: **637** total invoices, **630** historical, **7** open, **₹3,60,000** outstanding, **2** high-risk invoices (`C-100`, `E-100`), **7** reminder alerts, **3** call previews (`A-100`, `B-100`, `C-100`), highest collection priority **Trader C**.

---

## Model Evaluation Results

Baseline evaluation recorded in `src/collectiq/resources/models/metrics.json` (chronological splits: `312` train / `49` validation / `98` test; cutoffs `2026-10-02` and `2026-10-23`; selected checkpoint epoch `188`):

| Model | Delay MAE (days) | Late Accuracy | Brier Score | First-Payment MAE (INR) |
| --- | ---: | ---: | ---: | ---: |
| **LSTM (`v0`)** | 1.118 | 89.8% | 0.0645 | ₹1,381.00 |
| **Baseline** (6-invoice mean) | 1.061 | 83.7% | 0.0935 | ₹1,153.06 |

*Lower MAE and Brier scores are better; higher accuracy is better.* On this synthetic benchmark, the LSTM improves late-settlement accuracy and probability calibration (Brier score), while the simple 6-invoice mean baseline has slightly lower delay and first-payment MAE. These synthetic results do not establish real-world accuracy.

---

## Project Directory Structure

```text
CollectIQ/
├── .github/
│   ├── workflows/            # CI tests/lint & manual Windows build
│   ├── ISSUE_TEMPLATE/       # Bug report & feature request templates
│   └── pull_request_template.md
├── src/
│   └── collectiq/
│       ├── __init__.py       # Package metadata
│       ├── __main__.py       # Entry point for python -m collectiq
│       ├── main.py           # Main PySide6 window & startup
│       ├── launcher.py       # Frozen executable modes (--audio, --verify)
│       ├── core/             # config, authentication, settings, paths
│       ├── database/         # connection, schema, ledger, backup
│       ├── ai/               # preprocessing, feature_engineering, lstm_model,
│       │                     # train, forecast, evaluation, versions
│       ├── services/         # importer, alerts, scheduler, voice, phone, exports
│       ├── ui/               # dashboard, design, insights, inbox,
│       │                     # voice_ui, call_ui, reports, center
│       ├── utils/            # validators, formatters, logger
│       └── resources/        # models, icons, demo_audio, samples
├── tests/
│   ├── unit/                 # Isolated unit tests
│   ├── integration/          # End-to-end DB, PDF/OCR, AI, export, UI tests
│   └── release/              # Frozen audio worker release tests
├── docs/
│   ├── architecture/         # System, DB, data-flow, and LSTM docs
│   ├── screenshots/          # Light & dark dashboard previews (v0.9)
│   ├── examples/             # Sample PDF & XLSX exports
│   ├── INSTALLATION.md
│   ├── USER_GUIDE.md
│   ├── MODEL.md
│   ├── TELEPHONY.md
│   └── DEVELOPMENT.md
├── scripts/                  # generate.py, build_app.py, install_local.py
├── deployment/windows/       # CollectIQ.iss, EnableDaily.ps1
├── .env.example
├── .gitignore
├── .gitattributes
├── pyproject.toml
├── requirements.txt
├── trial-requirements.txt
├── Start.bat
├── Install.bat
├── Build-Windows.bat
├── CHANGELOG.md
├── CONTRIBUTING.md
└── SECURITY.md
```

---

## Installation Instructions

### Clone the Repository
```powershell
git clone https://github.com/241ai023/CollectIQ.git
cd CollectIQ
```

### Quick Start (Windows)
Double-click `Start.bat` in the repository root. It creates `.venv` with Python 3.12, installs dependencies, registers the editable package, and launches CollectIQ.

### Editable Python Installation (Development)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for per-user installation (`Install.bat`), Tesseract OCR setup, optional PyTorch training dependencies, and Task Scheduler registration, and [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for editor setup and linting (`ruff check .`).

---

## Application Usage

```powershell
.\.venv\Scripts\python.exe -m collectiq
```

Or double-click `Start.bat`. Follow [docs/USER_GUIDE.md](docs/USER_GUIDE.md) for step-by-step instructions on importing `6-month.pdf`, exploring the **22 Dec 2026** demo dashboard, playing multilingual voice reminders, exporting reports (`docs/examples/CollectIQ-demo.xlsx` and `CollectIQ-demo.pdf`), and managing backups.

---

## Testing Instructions

Run the complete nested test suite (36 tests across `unit/`, `integration/`, and `release/`):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

*Note:* The OCR test (`tests/integration/test_reports.py::ImportTests::test_ocr`) requires Tesseract OCR with English (`eng`) data installed on `PATH` or at `C:\Program Files\Tesseract-OCR\tesseract.exe`.

---

## Windows Build Instructions

Build the standalone portable application (`dist\CollectIQ\CollectIQ.exe`) and run automated offline verification (`--verify`):

```powershell
Build-Windows.bat
```

If **Inno Setup 6** is installed, `Build-Windows.bat` also compiles `deployment\windows\CollectIQ.iss` to produce `release\CollectIQ_Setup.exe`.

---

## Privacy and Security

- **Local-only data:** User databases live at `%LOCALAPPDATA%\CollectIQ\demo.sqlite` and are never bundled into releases.
- **Passwords:** Hashed with **Argon2id** (minimum 10 characters).
- **Important caveat:** SQLite databases, backups, exports, and local recordings are **not encrypted at rest**. Do **not** store real customer data or secrets inside the application.
- **Optional telephony:** Credentials stay in temporary session environment variables (see `.env.example` and [docs/TELEPHONY.md](docs/TELEPHONY.md)).

See [SECURITY.md](SECURITY.md) for the complete policy.

---

## Known Limitations

- Built and evaluated exclusively on **synthetic data** for seven traders (`A`–`G`).
- Predicts **late settlement**, not credit default or bad-debt probability.
- Live **Twilio telephone calling** has **not** been verified on a real phone line in this release.
- Scanned PDF OCR requires an external **Tesseract OCR** installation (only the fixed sample header layout is supported).
- Local SQLite databases and backups are **unencrypted**.
- Generated Windows executables/installers are **unsigned**; Inno Setup packaging requires Inno Setup 6 on the build machine.
- In-app retraining updates only delay and late-risk output heads (no instalment-level labels exist in cumulative PDFs).

---

## Future Enhancements

- Real-world anonymized dataset benchmarking and probability calibration studies.
- Support for customizable/multi-template invoice CSV, Excel, and PDF layouts.
- Optional SQLCipher database encryption at rest.
- Verified end-to-end automated calling and callback workflow with production compliance checks.
- Asynchronous background OCR and report export workers for large ledgers.

---

## Contributing

Contributions, bug reports, and architecture feedback are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and use the templates under `.github/`.

> **License Notice:** No software license has been chosen yet. Please contact the author before redistributing or reusing this repository outside academic review.

---

## Author Information

**Shafan Z.**
Repository: [https://github.com/241ai023/CollectIQ](https://github.com/241ai023/CollectIQ)
Project: *CollectIQ — AI-Based Debtor Payment Prediction and Proactive Collection System*
Version: `v1.0.0-rc.1` (`v1.0 RC1`)
