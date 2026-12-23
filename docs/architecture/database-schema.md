# Database Schema

CollectIQ stores all local state in a single SQLite database at:

```text
%LOCALAPPDATA%\CollectIQ\demo.sqlite
```

All table and column definitions are centralized in `src/collectiq/database/schema.py` and remain backward-compatible with **CollectIQ v0.8–RC1**.

```mermaid
erDiagram
    users {
        TEXT name PK "COLLATE NOCASE"
        TEXT digest "Argon2id hash"
        TEXT role "Admin | Executive"
    }
    traders {
        TEXT name PK
        TEXT language "English | Tamil | Hindi"
    }
    invoices {
        TEXT id PK
        TEXT trader FK
        TEXT issued "ISO date"
        TEXT original_due "ISO date"
        TEXT due "ISO date"
        INTEGER amount "CHECK > 0"
    }
    payments {
        TEXT invoice PK_FK
        TEXT paid_on PK "ISO date"
        INTEGER amount "CHECK > 0"
    }
    report_rows {
        TEXT trader
        TEXT invoice PK
        TEXT issued
        TEXT original
        TEXT due
        INTEGER amount
        INTEGER paid
        TEXT paid_on "ISO date or -"
    }
    reminder_log {
        TEXT invoice "UNIQUE(invoice,due,kind)"
        TEXT due "UNIQUE(invoice,due,kind)"
        TEXT kind "UNIQUE(invoice,due,kind)"
        INTEGER balance
        TEXT band
        TEXT created
        INTEGER seen "0 | 1"
        INTEGER shown "0 | 1"
    }
    preferences {
        TEXT k PK
        TEXT v "JSON value"
    }
    builds {
        INTEGER id PK
        TEXT created "CURRENT_TIMESTAMP"
        BLOB weights "NumPy .npz archive"
        TEXT stats "JSON metrics"
    }
    audio_demo {
        TEXT played
        TEXT preview_date
        TEXT invoice
        TEXT language
        TEXT status
        REAL seconds
    }
    phone_tests {
        INTEGER id PK
        TEXT stamp
        TEXT invoice
        TEXT language
        TEXT mode "Demo | Trial"
        TEXT sid UNIQUE
        TEXT state
        TEXT reply
        INTEGER seconds
    }

    traders ||--o{ invoices : has
    invoices ||--o{ payments : receives
```

## Notes on Separation of Data

- **Demo Queue (`traders`, `invoices`, `payments`, view `balances`)**: Fixed synthetic demonstration ledger seeded on first launch (`seed=42`) anchored to the system date.
- **Imported Workspace (`report_rows`)**: Stores validated invoices imported from debtor PDFs (e.g., `6-month.pdf`). Completely separate from the Demo Queue; drives AI forecasts, Overview dashboard, Smart Alerts, voice demos, and exported reports.
- **View `balances`**: Dynamically joins `invoices` and `payments` to compute `remaining` (`amount - coalesce(sum(paid), 0)`) and `settled` (`max(paid_on)`).
- **Encryption Notice**: Local SQLite files and backups are **unencrypted**; do not store real customer or financial records.
