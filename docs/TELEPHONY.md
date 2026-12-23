# Voice & Optional Telephony Guide

CollectIQ supports **fully offline voice reminders and IVR keypad simulation** out of the box, plus an **optional, strictly guarded Twilio trial self-test** for administrators.

> [!CAUTION]
> Live Twilio telephone calling has **not** been verified on a real handset in this release candidate. Do **not** upgrade to a paid plan, purchase phone numbers, enter payment details, or place calls to real customers.

## Offline Classroom Demo (Recommended)

No credentials, internet access, or phone numbers are needed:

1. Open **Smart alerts**, set the preview date to **22 December 2026**, and click **Voice demo**.
2. Select `A-100`, `B-100`, or `C-100` and pick **English**, **தமிழ்**, or **हिन्दी**.
3. Playback modes:
   - **Offline synth:** Plays the 9 bundled WAV clips in `src/collectiq/resources/demo_audio/` or synthesizes audio locally via `espeakng-loader`.
   - **Windows:** Uses Windows SAPI (`pywin32`), preferring Indian locales (`en_IN`, `ta_IN`, `hi_IN`), and falls back to offline audio if no matching desktop voice exists.
   - **Recording:** Plays a user-selected local 16-bit PCM `.wav` file.
4. Click **IVR / Trial** to simulate responses (`1 · Commitment`, `2 · Callback`, `No answer`). Logs are stored locally in the `phone_tests` table and never alter invoice balances.

## Optional Twilio Trial Self-Test (Admin Only)

Only proceed if you already have an active **Twilio Trial** account, free voice minutes, a trial voice number outside India, and your own verified `+91` mobile handset.

1. Install optional telephony dependencies:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r trial-requirements.txt
   ```
2. Set session-only environment variables in PowerShell (see `.env.example` — **never** commit or share your Auth Token):
   ```powershell
   $env:CIQ_SID = Read-Host 'Twilio Account SID'
   $env:CIQ_TOKEN = [System.Net.NetworkCredential]::new('', (Read-Host 'Auth token' -AsSecureString)).Password
   $env:CIQ_FROM = Read-Host 'Trial voice number with +country code (non-+91)'
   $env:CIQ_SELF = Read-Host 'Your verified +91 mobile number'
   $env:CIQ_CALLBACK = Read-Host 'Public HTTPS URL ending in /ivr'
   ```
3. Start the local webhook receiver and CollectIQ from the repository root:
   ```powershell
   Start-Process .\.venv\Scripts\python.exe -ArgumentList '-m', 'collectiq.services.phone'
   .\.venv\Scripts\python.exe -m collectiq
   ```
4. Expose only `127.0.0.1:8787/ivr` via your own HTTPS tunnel matching `CIQ_CALLBACK` (`https://<host>/ivr`, no trailing slash or query string).
5. Sign in as `Admin`, open **Voice demo → IVR / Trial**, verify the last 4 digits of your handset, check the consent box, and confirm one call.

## Safety Controls Enforced in `collectiq/services/phone.py`

- Blocks non-`Trial` or inactive Twilio accounts before creating a call.
- Uses a **generic translated TwiML script** containing **no invoice IDs, balances, trader names, or personal recordings**.
- Caps call timeout to `20s` and call duration to `60s`.
- Validates `X-Twilio-Signature` and `AccountSid` on every incoming `POST /ivr` webhook.
- Records only the first valid DTMF digit (`1` or `2`).
- Never performs automatic dialing, retries, or paid fallbacks.
