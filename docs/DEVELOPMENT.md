# Developer Guide

This guide explains the repository layout, module conventions, testing commands, and build workflows for extending or maintaining CollectIQ.

## Package Layout (`src/collectiq/`)

| Subpackage | Responsibility | Allowed Dependencies |
| --- | --- | --- |
| `core/` | Constants (`config.py`), resource/data paths (`paths.py`), Argon2 auth (`authentication.py`), JSON preferences (`settings.py`) | Standard library, `argon2-cffi`, `database.schema`, `utils.validators` |
| `database/` | SQLite connections (`connection.py`), DDL (`schema.py`), CRUD/seeding (`ledger.py`), backup/restore (`backup.py`) | Standard library, `core.config`, `core.paths` |
| `ai/` | History selection (`preprocessing.py`), feature scaling (`feature_engineering.py`), NumPy LSTM (`lstm_model.py`), metrics (`evaluation.py`), retraining (`versions.py`), prediction & portfolio logic (`forecast.py`), optional PyTorch trainer (`train.py`) | `numpy`, `core`, `database.ledger`, `utils.formatters` (`torch` lazy-imported only in training) |
| `services/` | PDF/OCR import (`importer.py`), alert rules (`alerts.py`), daily check helper (`scheduler.py`), speech (`voice.py`), Twilio trial (`phone.py`), XLSX/PDF/CSV export (`exports.py`) | `core`, `database`, `ai`, `utils`, third-party I/O libs |
| `ui/` | Themes/icons (`design.py`), Overview (`dashboard.py`), Analysis tabs (`insights.py`), Alerts popup (`inbox.py`), Voice studio (`voice_ui.py`), IVR dialog (`call_ui.py`), PDF import dialog (`reports.py`), Reports/Settings/Backup (`center.py`) | `PySide6`, `core`, `database`, `ai`, `services`, `utils` |
| `utils/` | Input/export validators (`validators.py`), INR/date formatting (`formatters.py`), stdlib logging (`logger.py`) | Standard library, `core.config` |
| `resources/` | Bundled read-only `models/`, `icons/`, `demo_audio/`, and `samples/` | Static assets only |

## Key Design Rules

- **No raw SQL in `ui/`:** All queries belong in `database/ledger.py` or `database/schema.py`.
- **No `sys.path` hacks:** Always use package imports (`from collectiq.database import ledger`).
- **Centralized paths:** Use `collectiq.core.paths` so source, editable install, wheel install, and PyInstaller builds behave identically regardless of working directory.
- **Keep mutable state out of `resources/`:** User databases, backups, and exports stay under `%LOCALAPPDATA%\CollectIQ\` or user-selected destinations.
- **Lazy optional imports:** Keep `torch`, `twilio`, `flask`, `waitress`, `openpyxl`, and `reportlab` imported inside the functions that need them so startup stays fast and lightweight.

## Local Development Environment Setup (`.venv`)

CollectIQ keeps two separate Python 3.12 virtual environments in the project root (both excluded from Git tracking via `.gitignore`):

- **`.venv/`** — Lightweight local development environment (`requirements.txt` + editable `collectiq` + `ruff`). Does **not** include PyTorch, Twilio/Flask/Waitress, or PyInstaller.
- **`.buildenv/`** — Dedicated release-building environment managed by `Build-Windows.bat` (preserved separately).

### 1. Create the Virtual Environment

From PowerShell in the project root:

```powershell
py -3.12 -m venv .venv
```

*(If the `py` launcher cannot locate Python 3.12, run the interpreter directly, e.g. `C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe -m venv .venv`.)*

### 2. Activate `.venv`

- **PowerShell:**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **Command Prompt (`cmd.exe`):**
  ```bat
  .venv\Scripts\activate.bat
  ```

*(You can also invoke `.venv\Scripts\python.exe` directly without activating.)*

### 3. Upgrade `pip` and Install Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### 4. Verify Code Quality, Tests, and Application

```powershell
# Ruff linting
.\.venv\Scripts\python.exe -m ruff check .

# Full automated test suite (OCR test requires external Tesseract OCR)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Offline end-to-end verification (uses a disposable temp database)
.\.venv\Scripts\python.exe -m collectiq.launcher --verify

# Launch desktop application
.\.venv\Scripts\python.exe -m collectiq
```

### 5. Editor Configuration (Antigravity / VS Code)

The workspace `.vscode/settings.json` (ignored by Git) sets `python.defaultInterpreterPath` to `${workspaceFolder}\.venv\Scripts\python.exe`, enables terminal activation, excludes `.venv` from searches, and sets `explorer.excludeGitIgnore: false` so `.venv` stays visible in the File Explorer while remaining untracked by Git.

### 6. Optional External Dependency: Tesseract OCR

Digital PDFs work without Tesseract. To run OCR on scanned PDFs (`src/collectiq/resources/samples/scan.pdf`) and pass `test_ocr`:

1. Install Tesseract OCR with English (`eng`) trained data (e.g., `winget install UB-Mannheim.TesseractOCR` or the UB-Mannheim Windows installer) to `C:\Program Files\Tesseract-OCR\`.
2. Ensure `tesseract.exe` is either at `C:\Program Files\Tesseract-OCR\tesseract.exe` or on `PATH`.
3. Verify installation:
   ```powershell
   & "C:\Program Files\Tesseract-OCR\tesseract.exe" --version
   & "C:\Program Files\Tesseract-OCR\tesseract.exe" --list-langs
   ```
   Confirm `eng` appears in the listed languages, then re-run `.\.venv\Scripts\python.exe -m unittest tests.integration.test_reports.ImportTests.test_ocr -v`.

## Common Developer Commands

```powershell
# Editable installation
.\.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation

# Run desktop app
.\.venv\Scripts\python.exe -m collectiq

# Run offline self-verification smoke test
.\.venv\Scripts\python.exe -m collectiq.launcher --verify

# Run full nested test suite
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Regenerate synthetic sample PDFs (src/collectiq/resources/samples/)
.\.venv\Scripts\python.exe scripts\generate.py

# Retrain baseline LSTM (requires optional PyTorch CPU install)
.\.venv\Scripts\python.exe -m collectiq.ai.train

# Build standalone Windows executable and run --verify
.\.venv\Scripts\python.exe scripts\build_app.py
```

## Subprocess Audio Architecture

To prevent a voice playback subprocess from opening a duplicate Qt GUI window:
- When running from source, `ui/voice_ui.py` spawns `sys.executable -m collectiq.services.voice` and passes JSON parameters on `stdin`.
- When running frozen (`PyInstaller`), `ui/voice_ui.py` writes `request.json` into a temporary directory and spawns `CollectIQ.exe --audio <dir>`, which `launcher.py` intercepts before Qt starts.
