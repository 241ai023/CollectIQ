# Contributing to CollectIQ

Thank you for your interest in improving CollectIQ! Because this repository is an academic desktop application built around synthetic data, please follow the guidelines below when proposing changes.

## Core Principles

1. **Preserve offline-first execution** — Do not make PyTorch, Tesseract, or Twilio mandatory for normal application startup or offline inference.
2. **Protect user data & privacy** — Never commit SQLite databases, `.env` files, API credentials, private voice recordings, or real customer PDFs.
3. **Preserve backward compatibility** — Keep `%LOCALAPPDATA%\CollectIQ\demo.sqlite` and existing v0.8+ backup schemas compatible unless a safe migration path is explicitly planned.
4. **No paid services or live calling in tests** — All automated tests must run offline using in-memory/temporary databases and mocked telephony clients.

## Development Workflow

1. Create a feature branch from `main`.
2. Install the project in editable mode in a Python 3.12 virtual environment:
   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt -r trial-requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e . --no-deps --no-build-isolation
   ```
3. Follow the modular package boundaries (`core`, `database`, `ai`, `services`, `ui`, `utils`). Keep raw SQL in `database/` and PySide6 code in `ui/`.
4. Keep code PEP 8 compliant with clear docstrings and type hints, and verify with Ruff if installed:
   ```powershell
   .\.venv\Scripts\python.exe -m ruff check src tests scripts
   ```
5. Run the complete test suite before opening a pull request:
   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```
6. Open a pull request using `.github/pull_request_template.md`, clearly listing passed, failed, and skipped tests.

## Licensing Notice

No open-source software license has been assigned to this repository yet. Please contact the author (**Shafan Z.**) before redistributing code or assets outside academic review.
