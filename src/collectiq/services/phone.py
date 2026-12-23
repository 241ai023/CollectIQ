"""Local IVR simulation and optional, strictly guarded Twilio trial self-test."""

from __future__ import annotations

import contextlib
import os
import sqlite3
from typing import Any
from xml.etree import ElementTree as ET

from collectiq.core.config import (
    TWILIO_CALLBACK_HOST,
    TWILIO_CALLBACK_PORT,
    TWILIO_ENV_VARS,
    TWILIO_MAX_CONTENT_LENGTH,
)
from collectiq.core.paths import get_database_path
from collectiq.database import ledger
from collectiq.database.schema import ensure_phone_tables
from collectiq.utils.validators import validate_twilio_settings

PROMPT: dict[str, str] = {
    "en": " Press 1 to confirm a payment commitment. Press 2 to request a callback.",
    "ta": " பணம் செலுத்துவதை உறுதிப்படுத்த ஒன்று அழுத்தவும். மீண்டும் அழைக்க இரண்டு அழுத்தவும்.",
    "hi": " भुगतान का वादा करने के लिए एक दबाएँ। दोबारा कॉल के लिए दो दबाएँ।",
}
CHOICES: dict[str, str] = {"1": "Commitment", "2": "Callback requested"}


def setup(db: sqlite3.Connection) -> None:
    """Ensure the ``phone_tests`` table exists."""
    ensure_phone_tables(db)


def xml(lang: str, callback: str) -> str:
    """Generate generic TwiML Gather markup with no customer or invoice details."""
    root = ET.Element("Response")
    gather = ET.SubElement(
        root,
        "Gather",
        numDigits="1",
        action=callback,
        method="POST",
        timeout="7",
    )
    code = {"en": "en-IN", "ta": "ta-IN", "hi": "hi-IN"}[lang]
    # Use synthetic information only on live self-tests.
    intro = {
        "en": "Collect IQ test. This is a sample payment reminder.",
        "ta": "இது ஒரு சோதனை. பணம் செலுத்துவதற்கான மாதிரி நினைவூட்டல்.",
        "hi": "यह एक परीक्षण है। यह भुगतान का एक नमूना अनुस्मारक है।",
    }[lang]
    say = ET.SubElement(gather, "Say", language=code, voice=f"Google.{code}-Standard-A")
    say.text = intro + PROMPT[lang]
    ET.SubElement(root, "Hangup")
    return ET.tostring(root, encoding="unicode")


def config() -> list[str]:
    """Read and validate optional ``CIQ_*`` Twilio trial environment variables."""
    values = [os.getenv(f"CIQ_{key}", "").strip() for key in TWILIO_ENV_VARS]
    return validate_twilio_settings(values)


def client() -> Any:
    """Construct a Twilio REST client from validated trial environment variables."""
    from twilio.http.http_client import TwilioHttpClient
    from twilio.rest import Client

    sid, token, *_ = config()
    return Client(sid, token, http_client=TwilioHttpClient(timeout=8))


def dial(api: Any, settings: list[str], lang: str) -> Any:
    """Place a single capped self-test call only on an active Twilio trial account."""
    sid, _, src, dst, url = settings
    account = api.api.accounts(sid).fetch()
    if account.type != "Trial" or account.status != "active" or account.sid != sid:
        raise ValueError("Blocked. Only active trial accounts are allowed.")
    return api.calls.create(
        to=dst,
        from_=src,
        twiml=xml(lang, url),
        timeout=20,
        time_limit=60,
    )


def respond(db: sqlite3.Connection, sid: str, digit: str) -> bool:
    """Record the first valid keypad digit for a trial Call SID."""
    if digit not in CHOICES:
        return False
    return ledger.update_trial_reply(db, sid, CHOICES[digit])


def run_webhook_server() -> None:
    """Start the local Waitress webhook server validating Twilio signatures."""
    from flask import Flask, Response, abort, request
    from twilio.request_validator import RequestValidator
    from waitress import serve

    account, secret, _, _, endpoint = config()
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = TWILIO_MAX_CONTENT_LENGTH

    @app.post("/ivr")
    def receive() -> Response:
        signature = request.headers.get("X-Twilio-Signature", "")
        valid = (
            RequestValidator(secret).validate(endpoint, request.form, signature)
            and request.form.get("AccountSid") == account
        )
        if not valid:
            abort(403)
        db_path = get_database_path()
        with contextlib.closing(sqlite3.connect(db_path)) as db:
            respond(db, request.form.get("CallSid", ""), request.form.get("Digits", ""))
        return Response("<Response><Hangup/></Response>", mimetype="text/xml")

    serve(app, host=TWILIO_CALLBACK_HOST, port=TWILIO_CALLBACK_PORT)


if __name__ == "__main__":
    run_webhook_server()
