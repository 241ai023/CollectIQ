<div align="center">

<img src="src/collectiq/resources/icons/CollectIQ.ico" alt="CollectIQ Logo" width="76" height="76" />

# CollectIQ

**AI-Based Debtor Payment Prediction and Proactive Collection System**

*Predict Payments. Prioritize Collections. Improve Cash Flow.*

![Version](https://img.shields.io/badge/version-v1.0.0--rc.1-00796e)
![Tests](https://github.com/by-shafan/CollectIQ/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/UI-PySide6-41cd52?logo=qt&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite-003b57?logo=sqlite&logoColor=white)
![ML](https://img.shields.io/badge/Inference-NumPy%20LSTM-013243?logo=numpy&logoColor=white)
![Training](https://img.shields.io/badge/Training-PyTorch%20(optional)-ee4c2c?logo=pytorch&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078d4?logo=windows&logoColor=white)

**Author:** Shafan Z. · **Repository:** [github.com/by-shafan/CollectIQ](https://github.com/by-shafan/CollectIQ)

</div>

---

## User manual

CollectIQ helps you see which invoices are unpaid, estimate when payment might arrive and choose which customer to follow up with first. In this walkthrough you’ll import fictional invoices, check why Trader C ranks first, listen to a reminder and save a report.

**[Download CollectIQ for Windows x64](https://github.com/by-shafan/CollectIQ/releases/download/v1.0.0-rc.1/CollectIQ-v1.0.0-rc.1-Windows-x64.zip)** · [Release files and checksums](https://github.com/by-shafan/CollectIQ/releases/tag/v1.0.0-rc.1) · [Printable user manual (PDF)](https://github.com/by-shafan/CollectIQ/releases/download/v1.0.0-rc.1/CollectIQ-User-Manual.pdf)

> [!IMPORTANT]
> **v1.0 RC1 is an academic prerelease.** Use the included fictional data. The app stores files locally without encryption. Keep real customer information out of this demo. The walkthrough makes no phone calls.

[Install](#1-download-and-install) · [Sign in](#2-create-your-account) · [Configure](#3-configure-your-workspace) · [Import](#4-import-the-sample) · [Dashboard](#5-find-the-first-invoice-to-review) · [Forecasts](#6-read-a-payment-forecast) · [Reminders](#7-preview-a-reminder) · [Reports](#8-export-a-report) · [Backups](#9-back-up-and-update) · [Troubleshooting](#troubleshooting)

### 1. Download and install

You need **Windows 10 or 11 (64-bit x64)**. To check, open **Settings → System → About** and look at **System type**. The portable app includes Python and the sample files. After downloading, you can complete the walkthrough offline without a GitHub account, API key or separate database.

1. Click **Download CollectIQ for Windows x64** above. Alternatively, open the [release page](https://github.com/by-shafan/CollectIQ/releases/tag/v1.0.0-rc.1), expand **Assets** and select **CollectIQ-v1.0.0-rc.1-Windows-x64.zip**. The two **Source code** archives are for developers and do not contain the Windows app.
2. Open **File Explorer → Downloads**. Right-click the ZIP, choose **Extract All**, select a folder you can find again and click **Extract**. Wait for extraction to finish.
3. Open the extracted **CollectIQ** folder. You should see **CollectIQ.exe** (shown as **CollectIQ** if extensions are hidden) and **_internal**. Keep them together. Opening the app from inside the ZIP or copying the executable alone can cause startup errors.
4. Double-click **CollectIQ.exe**. The account screen should open. This is a portable installation, so there is no setup wizard. For quicker access, right-click the executable and choose **Show more options → Send to → Desktop (create shortcut)** on Windows 11, or **Send to** on Windows 10.
5. Next time, open the same executable or shortcut. You only need to extract the ZIP once.

<details>
<summary>Windows shows a warning or you want to check the download</summary>

This build is unsigned. Confirm you downloaded it from **by-shafan/CollectIQ**. Open PowerShell in the folder containing the ZIP and run:

```powershell
Get-FileHash .\CollectIQ-v1.0.0-rc.1-Windows-x64.zip -Algorithm SHA256
```

Compare the full hash with the ZIP entry in **SHA256SUMS.txt** under release Assets. If they differ, discard the file. If Windows or your organization blocks the app, ask your administrator to review it. Keep security protections enabled.

</details>

### 2. Create your account

1. On a new workspace, enter a username and a password of **at least 10 characters**. Store the password securely.
2. Click **Create local administrator**. CollectIQ signs you in and opens the **Demo queue** if no invoices have been imported.
3. If you see **Sign in** instead, the current Windows profile already has a workspace. Use your existing CollectIQ credentials or ask its administrator to add you. A GitHub password is unnecessary.
4. Try double-clicking a Demo queue invoice. You’ll see a reminder preview or a message that no call is due. Select a row and click **View selected trader’s payment history** to explore it. The queue uses your computer’s date and stays separate from imported invoices.

<img src="docs/screenshots/rc1-account.png" alt="Create local administrator with username and password fields" width="410">

### 3. Configure your workspace

The defaults work for the walkthrough. Keep the original **v0** model and default risk thresholds to reproduce the results below.

1. As Admin, choose **Reports & settings → Preferences**. Executives see **Reports** and can skip to the import.
2. Leave **Low risk up to** at **30%** and **Medium risk up to** at **60%**. Above 60% is High. If you change these later, keep the Low limit below Medium.
3. Choose whether to show **Automatic popup reminders while signed in**. You can still open **Smart alerts** manually. Select your default language and **Offline synth** for local playback.
4. Click **Save preferences**, then close the window. Use **Dark mode** or **Light mode** near the bottom of the sidebar to change the appearance.
5. To give someone else access on this same Windows profile, select **Add executive**, enter a unique username and a password of at least 10 characters, then click **Add collection executive**. Select **Sign out** so they can sign in. Someone using a different PC creates their own local workspace.

**Executives** can import invoices, view forecasts, practice reminders and export reports. **Admins** also manage accounts, preferences, models, backups and optional trial controls.

### 4. Import the sample

Use a fresh workspace for the expected totals. Saving adds invoices to the local database. If it already has data, make a backup first.

1. Select **Import PDF → Open PDF for review**.
2. In the file picker, return to the folder containing **CollectIQ.exe**. Open **_internal → collectiq → resources → samples → 6-month.pdf**. If running from source, use `src/collectiq/resources/samples/6-month.pdf`.
3. Check for **637 rows**. Compare the dates, invoice codes and amounts with the PDF. Double-click a cell to correct it. If you opened the wrong file, select **Discard preview and show saved invoices**.
4. Click **Validate and calculate ageing**. Ageing groups unpaid balances by how long they are overdue. This preview uses today’s date. Fix any flagged row, then validate again after every edit.
5. Click **Save reviewed rows**. On the first import, expect **637 added** and **0 duplicates skipped**. Acknowledge the message and close the import window. Of the 637 invoices, 630 are fully paid and seven remain open.

![Sample PDF review table and validation buttons](docs/screenshots/rc1-import.png)

**Why six months?** A forecast needs six earlier settlements for the same trader. The seven invoices in `1-month.pdf` alone do not provide that history. The `scan.pdf` file is for testing optional text recognition.

### 5. Find the first invoice to review

1. Select **Overview**. In **Start date**, use the calendar to choose **22 Dec 2026**. Leave the Windows clock unchanged. The dashboard, alert preview and export each have their own date control.
2. Confirm the figures below. Dates affect ageing and the projection window. The app uses current saved balances, so changing the date does not restore an earlier database.
3. Read **Collection priority** from the top. Trader C’s invoice **C-100** has the highest priority. Its balance is **₹80,000**, due **24 Dec 2026**.
4. Hover over a chart row for its amount. Click **14–20** in **Projected settlements** to isolate C-100. Click again or choose **Reset filters**. Search for **E-100** or switch **All bands** to **High**, then clear the filters.

![Overview with seven open invoices and C-100 first](docs/screenshots/rc1-overview.png)

| Check on 22 Dec 2026 | Expected result |
| --- | --- |
| Outstanding (total still owed) | ₹3,60,000 across 7 invoices |
| Past due | ₹0 |
| High risk | 2 invoices, C-100 and E-100 |
| Projected final settlements within 30 days | ₹3,60,000 |

An invoice can be high risk before it is overdue. Past due describes what is already late. Risk estimates what may happen later.

### 6. Read a payment forecast

1. Select **Payment forecasts** and type **C-100**. Clear the search and type **High** to compare both high-risk invoices.
2. Check **Settlement** against the agreed due date. For C-100, the model estimates final payment on **8 Jan 2027**, about 15 days late. **First receipt** is the estimated initial payment (₹79,830), which may arrive earlier.
3. Read **Late risk** as the estimated chance of paying after the due date. It does not measure default. **Priority** multiplies the outstanding balance by late risk. For C-100, ₹80,000 × 99.9% = **₹79,920**. The full amount owed remains ₹80,000.
4. Open **Trader history** and filter by **C**. Compare settled and late counts, average delay and due-date revisions. For C-100, all six earlier invoices used for this prediction were late.
5. **Model evaluation** compares the original v0 model with a simple average on fictional data. Lower average errors are better. These results do not establish real-world accuracy.

### 7. Preview a reminder

1. Open **Smart alerts**. Set **Preview date only** at the bottom right to **22 Dec 2026**. On **Selected date**, expect **7 alerts**. A-100, B-100 and C-100 are due in two days and qualify for **Call preview**. The other four are popup reminders.
2. **History** shows logged reminders. Use **Mark all history read** only after reviewing them. Return to **Selected date** and click **Voice demo**.
3. Choose **C-100** in the first list and **English**, **Tamil** or **Hindi** in the second. Verify the script mentions Trader C, ₹80,000 and **24 December 2026**. The reminder uses the agreed due date.
4. Select **Offline synth → Play demo**. Listen through your speakers or headphones. Click **Stop** to end early and check **Recent local playback**. **Windows** uses installed voices with an offline fallback. **Recording** accepts a local 16-bit PCM WAV file.
5. For optional keypad practice, click **IVR / Trial**. Under **OFFLINE PRACTICE**, choose **1 · Commitment**, **2 · Callback** or **No answer**. Review the result and close the dialogs. Practice leaves invoice balances unchanged.

![Selected date with three call previews, four popup reminders and the Voice demo button](docs/screenshots/rc1-alerts.png)

> **Stay in offline practice.** The separate **Place one real trial call** control can dial a real number if configured. Live Twilio calling is disabled by default and unverified. No telephony setup is needed for this guide.

### 8. Export a report

1. Open **Reports & settings → Reports** (Admin) or **Reports** (Executive). Set **Ageing and forecast start** to **22 Dec 2026**.
2. Under **Report**, choose **Collection priority**. Under **Format**, choose **PDF (.pdf)**. For all nine sections together, choose **All reports** with PDF or Excel. CSV accepts one section at a time.
3. Click **Export report**, select a folder and give the file a new name such as `Priority-22-Dec-2026.pdf`. Keep the matching extension. Click **Save** and check the saved path at the bottom.
4. Open the file in File Explorer. C-100 should be first with balance **80000** and priority **79920**. Repeat with **AI forecasts** to see predicted dates and first receipts.
5. Review the file before sharing. All reports includes notification, playback and keypad history. Close the dialog and select **Sign out** when finished.

![Reports tab with date, report type, format and export button](docs/screenshots/rc1-reports.png)

### 9. Back up and update

The application stores your workspace in `%LOCALAPPDATA%\CollectIQ\demo.sqlite`. Different app folders under the same Windows profile can share this file. A report export cannot restore your accounts.

1. **Back up.** As Admin, open **Reports & settings → Backup and restore → Create new backup**. Save the dated `.sqlite` file in a private location outside the application folder. Check for **Backup saved to**. Backups contain accounts, imports, history, preferences and model versions. They are unencrypted.
2. **Update.** After backing up, close CollectIQ. Extract the new portable ZIP into a separate folder. Launch the new executable, sign in and verify your records before retiring the old folder. Update desktop shortcuts if necessary.
3. **Restore only if needed.** Select **Restore trusted backup**, choose your own backup and read the warning. **Yes replaces all accounts and records** and signs you out. Note the automatic safety copy location first. Sign in with credentials from the restored backup.
4. **Remove the portable app.** Close it and remove its extracted folder and shortcut. The separate local database remains. When sharing CollectIQ, distribute the original release ZIP without any backups or personal exports.

<details>
<summary>Optional Admin task: compare model versions</summary>

Back up first. Open **Reports & settings → Model versions → Retrain outputs on saved settlements**. Training needs enough settled examples including both on-time and late payments. Compare the candidate with the previous model. Creating a candidate leaves the current model active. Choose a version and click **Activate selected version / roll back** to switch. Choose **v0** to return to the original. Retraining adjusts delay and late risk only.

</details>

### Troubleshooting

| Symptom | What to do |
| --- | --- |
| No executable after download | Check the ZIP name. Download the **Windows-x64.zip** asset and extract the entire folder. |
| The Demo queue is visible but Overview is empty | Complete **Save reviewed rows**, close the import window and open **Overview**. |
| Save is disabled | Correct the flagged row and validate again. Saved rows are read-only. |
| Duplicate or conflicting invoice | Exact matches are skipped. Changed details under an existing ID stop the batch. Compare the original PDF with the saved invoice before retrying. |
| Missing forecasts or empty tables | Clear searches and reset filters. For **Insufficient history**, import the six-month file. If a table stays blank, export **AI forecasts** or **Collection priority**. |
| Dates, amounts or alert counts differ | Confirm v0, the default cutoffs and the saved sample. Set 22 Dec 2026 separately in Overview, Smart alerts and Reports. The import preview uses today. |
| No voice options or sound | Check for **Call preview** on the selected date. Choose **Offline synth**, check Windows audio output and read the playback result. |
| Scan fails | Try a digital sample first. Scans need Tesseract OCR with English data on PATH or at `C:\Program Files\Tesseract-OCR\tesseract.exe`. Check every recognized cell against the original. |
| Settings or backups are missing | Ask the local Admin. Executive accounts only have the Reports tab. |

#### Supported PDF layout

CollectIQ expects a specific text table. Start every page with these eight headings and use spaces between fields. This example shows an unpaid invoice.

```text
Trader Invoice Issued     Original   Due        Amount Paid PaidOn
C      C-100   2026-12-22 2026-12-24 2026-12-24 80000  0    -
```

- Use a trader code A through G and the same letter followed by a hyphen and three digits for the invoice.
- Use YYYY-MM-DD. **Original** is the first due date and **Due** is the current one. Both must be on or after **Issued**. Future issue and payment dates fail validation.
- Enter whole rupees without currency symbols or commas. Amount must be positive. Paid must be between zero and Amount. Use a dash for **PaidOn** when unpaid, otherwise use the payment date between issue and today.

Still stuck? [Open an issue](https://github.com/by-shafan/CollectIQ/issues/new/choose) with the version, Windows edition, steps and error text. Remove personal information and never attach a database or credentials.

---

## Project Overview

**CollectIQ** is a local-first Windows desktop application designed to help credit and accounts-receivable teams predict **when** debtors are likely to settle open invoices, **prioritize** follow-ups by late-payment risk and balance exposure, and trigger **proactive multilingual reminders** — all without relying on cloud servers or paid APIs.

> [!NOTE]
> CollectIQ v1.0 RC1 is an **academic release candidate** using **synthetic demonstration data** (traders `A`–`G`). Live Twilio telephone calling remains **unverified** and is strictly optional and disabled by default.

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

## Run from source (developers)

For the portable Windows download, follow the [user manual](#user-manual). To work with the code, install Git and 64-bit Python 3.12 with the Windows Python launcher. Open PowerShell in a writable folder and run:

```powershell
git clone https://github.com/by-shafan/CollectIQ.git
cd CollectIQ
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r trial-requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps
.\.venv\Scripts\python.exe -m collectiq
```

Repeat the last command to launch again. For a clean checkout using Start.bat or Install.bat, install setuptools>=68 in the relevant environment before using an editable install without build isolation. See [installation options](docs/INSTALLATION.md) and [development notes](docs/DEVELOPMENT.md).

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
.\Build-Windows.bat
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
Repository: [https://github.com/by-shafan/CollectIQ](https://github.com/by-shafan/CollectIQ)
Project: *CollectIQ — AI-Based Debtor Payment Prediction and Proactive Collection System*
Version: `v1.0.0-rc.1` (`v1.0 RC1`)
