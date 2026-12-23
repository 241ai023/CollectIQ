# System Architecture

CollectIQ is structured as a layered, local-first desktop application using the Python `src/` layout (`src/collectiq/`).

```mermaid
flowchart TB
    Entry["Entry Points<br/>__main__.py / launcher.py / main.py"]
    UI["UI Layer (PySide6)<br/>dashboard, insights, inbox, voice_ui,<br/>call_ui, reports, center, design"]
    Services["Services Layer<br/>importer, alerts, scheduler,<br/>voice, phone, exports"]
    AI["AI / ML Layer (NumPy + optional PyTorch)<br/>preprocessing, feature_engineering,<br/>lstm_model, forecast, evaluation, versions, train"]
    Core["Core Layer<br/>config, paths, authentication, settings"]
    DB["Database Layer (SQLite)<br/>connection, schema, ledger, backup"]
    Utils["Utils Layer<br/>validators, formatters, logger"]
    Res["Bundled Resources (read-only)<br/>model.npz, metrics.json, icon,<br/>demo_audio WAVs, sample PDFs"]
    LocalData["Local User Data<br/>%LOCALAPPDATA%\\CollectIQ\\demo.sqlite"]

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
    AI --> Utils
    Core --> DB
    Core --> Utils
    DB --> Core
    Core --> Res
    DB --> LocalData
```

## Layer Responsibilities

1. **Entry Points (`main.py`, `__main__.py`, `launcher.py`)**: Starts the Qt event loop, supports `python -m collectiq`, and handles PyInstaller CLI modes (`--audio` for isolated playback workers and `--verify` for offline smoke checks).
2. **UI Layer (`collectiq.ui`)**: Pure PySide6 presentation layer covering login, sidebar navigation, interactive Overview charts, forecast tables, alerts inbox, voice studio, IVR keypad practice, PDF import preview, and Reports & Settings. Contains zero raw SQL queries and zero model-training logic.
3. **Services Layer (`collectiq.services`)**: Encapsulates external I/O and workflows — digital PDF parsing (`pdfplumber`), optional Tesseract OCR, reminder staging, background scheduling, speech playback (Windows SAPI / eSpeak NG / WAV), optional Twilio trial self-test, and XLSX/PDF/CSV report exports.
4. **AI / ML Layer (`collectiq.ai`)**: Implements leakage-free sequence preprocessing, 4-feature scaling, pure NumPy LSTM inference, risk classification, portfolio priority ranking, metrics calculation, output-head fine-tuning, and optional PyTorch baseline training.
5. **Core Layer (`collectiq.core`)**: Holds application constants, PyInstaller-safe path resolution, Argon2 password authentication, and persistent JSON preferences.
6. **Database Layer (`collectiq.database`)**: Manages SQLite connections with foreign keys enabled, centralized DDL definitions (`schema.py`), seeding and allow-listed CRUD queries (`ledger.py`), and validated backups/restores (`backup.py`).
7. **Utils Layer (`collectiq.utils`)**: Provides shared validators (credentials, invoices, thresholds, Twilio env vars, CSV formula guard), Indian rupee/date formatters, and lightweight logging helpers.
