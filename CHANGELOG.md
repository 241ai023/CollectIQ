# Changelog

All notable releases and milestones of **CollectIQ** are summarized below.

## v1.0 RC1 — Modular Repository Restructuring

### Changed
- Restructured flat codebase into a standard `src/collectiq/` Python package with dedicated `core`, `database`, `ai`, `services`, `ui`, `utils`, and `resources` subpackages.
- Added `pyproject.toml` for editable/standard package installation (`python -m pip install -e .` and `python -m collectiq`).
- Centralized filesystem and PyInstaller resource paths in `src/collectiq/core/paths.py`, keeping `%LOCALAPPDATA%\CollectIQ\demo.sqlite` unchanged.
- Centralized SQLite schema definitions and repository queries in `database/schema.py` and `database/ledger.py`, keeping UI modules free of raw SQL.
- Extracted shared preprocessing, feature engineering, NumPy LSTM inference, evaluation metrics, and optional PyTorch training into `src/collectiq/ai/`.
- Reorganized automated tests into `tests/unit/`, `tests/integration/`, and `tests/release/`.
- Moved Windows installer and Task Scheduler files into `deployment/windows/`, and developer/build scripts into `scripts/`.
- Updated `Start.bat`, `Install.bat`, `Build-Windows.bat`, `scripts/build_app.py`, and `scripts/install_local.py` for the `src/` layout and safe relative paths.
- Added GitHub repository configuration (`.gitignore`, `.gitattributes`, `.env.example`, CI workflows, issue/PR templates) and structured documentation under `docs/`.

### Preserved
- Exact trained LSTM weights (`model.npz`), baseline metrics (`metrics.json`), application icon (`CollectIQ.ico`), 9 offline demo WAV files, and 4 synthetic sample PDFs.
- Existing UI design, light/dark themes, database schema compatibility (v0.8–RC1), RBAC authentication, and Windows `--audio` / `--verify` executable modes.

---

## v1.0 RC1 — Initial Release Candidate
- Added per-user Windows local installer (`Install.bat`), isolated PyInstaller release builder (`Build-Windows.bat`), Inno Setup script, and `--verify` / `--audio` executable modes.
- Added sidebar navigation, persistent light/dark theme toggle, and search filters for forecasts and trader history.

## v0.9 — Collections Dashboard
- Added interactive Overview dashboard with KPI cards, overdue ageing bar chart, 30-day projected settlement chart, click-to-filter priority queue, and CSV/Excel/PDF reporting.

## v0.8 — Reports & Settings
- Added nine-section Excel/PDF exports, single-section CSV exports, shared preferences, SQLite backup/restore with safety copy, and NumPy output-head retraining with version rollback.

## v0.7.1 — Windows Speech Fix
- Switched Windows desktop voice playback to direct SAPI via `pywin32`, preferring installed Indian voices with automatic offline WAV fallback.

## v0.7 — IVR Practice & Optional Trial Integration
- Added local IVR keypad simulation (commitment, callback, no answer) and optional, strictly guarded Twilio trial self-test integration.

## v0.6 — Local Voice Previews
- Added multilingual reminder script generation (English, Tamil, Hindi), 9 bundled WAV demo clips, and local eSpeak NG synthesis.

## v0.5 — Smart Alerts
- Added stage-based alert classification, deduplicated `reminder_log`, periodic popup notifications, and optional daily Windows Task Scheduler script.

## v0.4 — AI Predictions
- Added 20-unit PyTorch LSTM baseline training and pure NumPy offline inference over six-invoice sequences.

## v0.3 — PDF & Ageing Workspace
- Added digital PDF parsing via `pdfplumber`, optional Tesseract OCR fallback for scanned PDFs, invoice validation, duplicate skipping, and ageing band calculations.

## v0.2 — Local Demo Queue & RBAC
- Added Argon2 password authentication (`Admin` / `Executive`), SQLite ledger, and deterministic synthetic seeding (630 settled + 7 open invoices).
