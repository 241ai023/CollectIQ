"""Centralized application constants and default configuration values."""

from datetime import date

APP_NAME = "CollectIQ"
APP_VERSION = "v1.0 RC1"
PACKAGE_VERSION = "1.0.0rc1"
APP_TITLE = "CollectIQ • Collections"
AUTHOR = "Shafan Z."

DATABASE_DIR_NAME = "CollectIQ"
DATABASE_FILENAME = "demo.sqlite"

MIN_PASSWORD_LENGTH = 10
SEQUENCE_LENGTH = 6
DEMO_SEED = 42
DEMO_DATE = date(2026, 12, 22)

REPORT_HEADER: list[str] = [
    "Trader",
    "Invoice",
    "Issued",
    "Original",
    "Due",
    "Amount",
    "Paid",
    "PaidOn",
]

AGEING_BANDS: list[str] = [
    "Not due",
    "0–30 days",
    "31–60 days",
    "61–90 days",
    "Over 90 days",
]

DEFAULT_RISK_LOW = 30
DEFAULT_RISK_MEDIUM = 60

DEFAULT_PREFERENCES: dict[str, int | bool] = {
    "low": DEFAULT_RISK_LOW,
    "medium": DEFAULT_RISK_MEDIUM,
    "popups": True,
    "voice": 1,
    "language": 0,
    "active": 0,
}

ALERT_POLL_INTERVAL_MS = 60_000
ALERT_INITIAL_DELAY_MS = 350

LANGUAGE_CODES: dict[str, str] = {
    "English": "en",
    "தமிழ்": "ta",
    "हिन्दी": "hi",
}

MONTH_NAMES: dict[str, list[str]] = {
    "en": [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ],
    "ta": [
        "ஜனவரி", "பிப்ரவரி", "மார்ச்", "ஏப்ரல்", "மே", "ஜூன்",
        "ஜூலை", "ஆகஸ்ட்", "செப்டம்பர்", "அக்டோபர்", "நவம்பர்", "டிசம்பர்",
    ],
    "hi": [
        "जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून",
        "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर",
    ],
}

VOICE_MODES: list[str] = ["Offline synth", "Windows", "Recording"]

TWILIO_CALLBACK_HOST = "127.0.0.1"
TWILIO_CALLBACK_PORT = 8787
TWILIO_ENV_VARS: tuple[str, ...] = ("SID", "TOKEN", "FROM", "SELF", "CALLBACK")
TWILIO_MAX_CONTENT_LENGTH = 32_768
