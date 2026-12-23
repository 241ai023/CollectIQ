# Security Policy

## Scope & Data Sensitivity

CollectIQ is an **academic, local-first desktop application** designed for **synthetic demonstration data**.

> [!WARNING]
> Local SQLite databases (`%LOCALAPPDATA%\CollectIQ\demo.sqlite`), backups, exported PDFs/XLSX/CSVs, and recorded WAV files are **not encrypted at rest**. Do **not** load real customer records, bank details, or personally identifiable information into this version.

## Authentication & Application Protections

- **Password hashing:** Local account passwords (minimum 10 characters) are hashed with Argon2id via `argon2-cffi`.
- **Role-based access control:** The first created account is `Admin`; subsequent accounts created by an admin receive the `Executive` role. Only `Admin` accounts can retrain/activate models, modify shared settings, create/restore backups, or access optional trial call controls.
- **CSV/Excel injection mitigation:** Exported strings starting with `=`, `+`, `@`, or `-` (excluding bare `-`) are prefixed with an apostrophe in `utils/validators.py`.
- **Telephony guardrails:** Optional Twilio trial integration rejects non-trial or inactive accounts, caps call duration to 60 seconds, sends no invoice or customer details, requires explicit user confirmation, and validates `X-Twilio-Signature` and `AccountSid` on the local `/ivr` callback endpoint.
- **Safe model loading:** NumPy `.npz` archives are loaded with `allow_pickle=False`.

## Credentials & Secrets

- Never store `CIQ_SID`, `CIQ_TOKEN`, `CIQ_FROM`, `CIQ_SELF`, or `CIQ_CALLBACK` in source code, screenshots, issue descriptions, or Git history.
- Use temporary PowerShell session environment variables as documented in [docs/TELEPHONY.md](docs/TELEPHONY.md).

## Reporting a Vulnerability

If you discover a security or privacy issue in CollectIQ, please do **not** post real secrets, exploit payloads, or sensitive local files publicly. Open a private note with the repository maintainer (**Shafan Z.**) describing the affected module, reproduction steps, and potential impact.
