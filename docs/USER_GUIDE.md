# User Guide

This guide walks through daily workflows in **CollectIQ v1.0 RC1** using the bundled synthetic demonstration data.

## 1. First Sign-In & Roles

- On first launch with an empty database, create a **local administrator** (`Admin`) with a username and a password of **at least 10 characters**.
- Admins can add additional **collection executives** (`Executive`) from **Tools → Add executive**.
- Both roles can view dashboards, import PDFs, inspect smart alerts, run local voice demos, and export reports.
- Only `Admin` accounts can retrain/activate model versions, change shared preferences, create/restore backups, or view optional Twilio trial controls.

## 2. Importing Synthetic Sample Reports

1. Click **Import PDF** in the sidebar.
2. Click **Open PDF for review** and choose `src/collectiq/resources/samples/6-month.pdf` (in a portable build, `_internal\collectiq\resources\samples\6-month.pdf`).
3. Inspect the preview table (double-click any cell to correct values; OCR imports must be verified against the original page).
4. Click **Validate and calculate ageing** to inspect overdue bands and enable saving.
5. Click **Save reviewed rows**. Exact duplicates are skipped automatically; conflicting invoice IDs abort the batch safely.

For the standard demonstration dataset (`6-month.pdf`), expect **637 saved invoices** (630 historical + 7 open) and **₹3,60,000** outstanding.

### Supported PDF Format
Each page must begin with the whitespace-separated header:

```text
Trader Invoice Issued Original Due Amount Paid PaidOn
```

- `Trader`: single letter `A`–`G`
- `Invoice`: matching code such as `A-100`
- `Issued`, `Original`, `Due`, `PaidOn`: ISO dates (`YYYY-MM-DD`, or `-` for unpaid)
- `Amount`, `Paid`: whole integer INR values (`0 <= Paid <= Amount`)

## 3. Overview Dashboard & Analysis Screens

Set the **Start date** filter to **22 Dec 2026** to reproduce the synthetic demonstration:

| Metric | Expected Demo Value |
| --- | --- |
| Total imported invoices | 637 |
| Historical settled invoices | 630 |
| Open invoices | 7 |
| Outstanding amount | ₹3,60,000 |
| High-risk invoices | 2 (`C-100`, `E-100`) |
| Reminder alerts (22 Dec 2026) | 7 |
| Call previews (22 Dec 2026) | 3 (`A-100`, `B-100`, `C-100`) |
| Highest collection priority | Trader C (`₹79,920`) |

- **Hover** over chart rows to view rupee amounts and percentage share.
- **Click** any chart row to cross-filter the collection priority table; click again or click **Reset filters** to clear.
- Use **Payment forecasts** and **Trader history** search boxes to filter by invoice ID, risk band, or trader code.
- Toggle **Dark mode / Light mode** in the sidebar; the preference persists in `%LOCALAPPDATA%\CollectIQ\demo.sqlite`.
- The **Demo queue** stays completely separate from imported PDFs and anchors its due dates to your computer's date on initial seed.

## 4. Smart Alerts & Local Voice Demo

1. Click **Smart alerts** in the sidebar (also runs automatically after login and every 60 seconds while signed in if enabled).
2. Set **Preview date only** to **22 Dec 2026** to inspect all 7 alerts (3 call previews + 4 popup-only reminders).
3. Click **Voice demo** to open the offline voice studio.
4. Select an eligible invoice (`A-100`, `B-100`, or `C-100`) and a language (**English**, **தமிழ்**, or **हिन्दी**).
5. Choose a playback mode:
   - **Offline synth:** Plays bundled WAV clips (9 matching demo scripts) or generates local speech via eSpeak NG.
   - **Windows:** Uses installed Windows SAPI voices (preferring Indian locales) and automatically falls back to offline audio (`Fallback` status) if unavailable.
   - **Recording:** Lets you pick a local 16-bit PCM WAV recording you read yourself.
6. Click **IVR / Trial** for local keypad simulation (`1 · Commitment`, `2 · Callback`, or `No answer`). Practice entries never modify invoice balances.

## 5. Reports & Settings

Open **Reports & settings** (or **Reports** for executives):

- **Reports tab:** Export all nine report sections to **Excel (`.xlsx`)** or **PDF (`.pdf`)**, or export a single section to **CSV (`.csv`)**. Sample outputs live in `docs/examples/`.
- **Model versions tab (Admin):** Fine-tune the delay and late-risk output heads on saved settlements using pure NumPy, compare metrics against the previous version, activate a candidate, or roll back to **v0**.
- **Preferences tab (Admin):** Configure risk band cutoffs (Low < Medium), automatic popups, default language, and default playback mode.
- **Backup and restore tab (Admin):** Create unencrypted private SQLite backups or restore a trusted v0.8+ backup (automatically creates a safety copy before replacing the active database and signs you out).
