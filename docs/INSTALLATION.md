# Installation Guide

CollectIQ **v1.0 RC1** targets **Windows 10/11 (64-bit)** and **Python 3.12 (64-bit)**.

## Option 1 — Quick Launch (`Start.bat`)

Run CollectIQ directly from the repository folder without creating desktop shortcuts:

1. Install 64-bit **Python 3.12** with the Windows Python launcher (`py`).
2. Double-click `Start.bat` from the repository root.
3. On first launch, `Start.bat` creates `.venv`, installs `requirements.txt`, installs `collectiq` in editable mode, and starts the desktop app.
4. Subsequent launches reuse `.venv` directly.

## Option 2 — Developer / Editable Install

From PowerShell in the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation
.\.venv\Scripts\python.exe -m collectiq
```

Optional extras:

- **PyTorch model retraining** (reproducing `model.npz` from scratch via `python -m collectiq.ai.train`):
  ```powershell
  .\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
  ```
- **Optional Twilio trial webhook & API client**:
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r trial-requirements.txt
  ```

## Option 3 — Per-User Windows Installation (`Install.bat`)

1. Close any running CollectIQ windows and optional webhook server.
2. Back up any existing data from **Reports & settings → Backup and restore**.
3. Double-click `Install.bat` (runs `scripts/install_local.py`).
4. The installer backs up `%LOCALAPPDATA%\CollectIQ\demo.sqlite` (if present), installs the source layout into `%LOCALAPPDATA%\Programs\CollectIQ-Source-RC1`, runs `--verify`, and creates **CollectIQ RC1** shortcuts on the Desktop and Start Menu.

To uninstall, close CollectIQ, delete `%LOCALAPPDATA%\Programs\CollectIQ-Source-RC1`, and remove the two **CollectIQ RC1** shortcuts. Leave `%LOCALAPPDATA%\CollectIQ` untouched if you want to keep your database.

## Option 4 — Standalone Executable & Inno Setup Installer (`Build-Windows.bat`)

To build a portable folder (`dist\CollectIQ\CollectIQ.exe`) requiring no Python on the target PC:

1. Run `Build-Windows.bat` on Windows x64 with Python 3.12.
2. It creates `.buildenv`, installs dependencies + `pyinstaller==6.22.3`, runs `scripts/build_app.py`, and executes `dist\CollectIQ\CollectIQ.exe --verify`.
3. Copy the **entire** `dist\CollectIQ` folder together to the presentation computer.
4. If **Inno Setup 6** (`ISCC.exe`) is installed, `Build-Windows.bat` also compiles `deployment\windows\CollectIQ.iss` to produce `release\CollectIQ_Setup.exe`.

> [!NOTE]
> Generated executables and installers are unsigned. Build from trusted source and follow local security policies.

## Optional: Tesseract OCR (for Scanned PDFs)

Digital PDFs work out of the box via `pdfplumber`. For image-only scanned PDFs (such as `src/collectiq/resources/samples/scan.pdf`), install **Tesseract OCR** with English (`eng`) trained data either:
- on your system `PATH`, or
- at `C:\Program Files\Tesseract-OCR\tesseract.exe`.

## Optional: Daily Background Reminder Check

For source installations using `.venv`, you can register a daily 9:00 AM Windows Task Scheduler entry by running from PowerShell:

```powershell
.\deployment\windows\EnableDaily.ps1
```

Remove it anytime with:

```powershell
Unregister-ScheduledTask -TaskName "CollectIQ Daily 05"
```

## Persistent Data Location

All local run modes on the same Windows account share:

```text
%LOCALAPPDATA%\CollectIQ\demo.sqlite
```

Bundled sample PDFs are located at:
- Source checkout: `src\collectiq\resources\samples\`
- Portable build: `dist\CollectIQ\_internal\collectiq\resources\samples\`
- Inno Setup install: `{app}\samples\`
