# Application Data Flow

The diagram below traces how debtor invoice PDFs enter CollectIQ, populate SQLite, feed the LSTM predictor, and drive alerts, voice playback, dashboards, and exports.

```mermaid
flowchart LR
    PDF["Debtor Report PDF<br/>(digital or scanned)"]
    Extract["services/importer.py<br/>pdfplumber / Tesseract OCR"]
    Preview["ui/reports.py<br/>Manual review & edit"]
    Validate["utils/validators.py<br/>Schema & conflict checks"]
    SQLite[("SQLite<br/>report_rows")]

    Pre["ai/preprocessing.py<br/>Last 6 settled before issue"]
    Feat["ai/feature_engineering.py<br/>(6 × 4) normalized features"]
    LSTM["ai/lstm_model.py<br/>NumPy LSTM forward pass"]
    Pred["ai/forecast.py<br/>Delay, settlement date,<br/>first receipt, late risk"]

    Dash["ui/dashboard.py<br/>KPIs, ageing & cash charts,<br/>priority queue"]
    Alerts["services/alerts.py<br/>Stage rules & reminder_log"]
    Voice["services/voice.py<br/>EN/TA/HI scripts, SAPI / eSpeak"]
    IVR["services/phone.py<br/>Local IVR / optional trial"]
    Export["services/exports.py<br/>XLSX / PDF / CSV reports"]

    PDF --> Extract --> Preview --> Validate --> SQLite
    SQLite --> Pre --> Feat --> LSTM --> Pred
    Pred --> Dash
    Pred --> Alerts --> Voice --> IVR
    SQLite --> Export
    Pred --> Export
```

## Subprocess Voice Playback Flow

```mermaid
sequenceDiagram
    participant UI as ui/voice_ui.py
    participant Proc as Subprocess Worker
    participant Voice as services/voice.py
    participant OS as Windows Audio / eSpeak NG

    alt Running from source / editable install
        UI->>Proc: python -m collectiq.services.voice
        UI->>Proc: stdin JSON payload
    else Running frozen (PyInstaller .exe)
        UI->>UI: Write request.json to temp dir
        UI->>Proc: CollectIQ.exe --audio <temp_dir>
    end
    Proc->>Voice: play(lang, text, mode, custom, winsound)
    Voice->>OS: Play recording / SAPI / bundled WAV / eSpeak WAV
    OS-->>Voice: Playback finished
    Voice-->>Proc: Status message
    Proc-->>UI: stdout or response.txt
    UI->>UI: Log result to audio_demo table
```
