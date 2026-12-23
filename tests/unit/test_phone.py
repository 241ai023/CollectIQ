"""Unit tests for Twilio trial safety guards, IVR replies, and TwiML generation."""

import sqlite3
import unittest
from unittest.mock import Mock

from collectiq.services import phone


class Trial(unittest.TestCase):
    def test_block(self):
        api = Mock()
        account = api.api.accounts.return_value.fetch.return_value
        account.type, account.status, account.sid = "Full", "active", "test"
        settings = ("test", "", "src", "dest", "https://example.com/ivr")
        with self.assertRaises(ValueError):
            phone.dial(api, settings, "en")
        api.calls.create.assert_not_called()
        account.type = "Trial"
        phone.dial(api, settings, "ta")
        api.calls.create.assert_called_once()

    def test_reply(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        phone.setup(db)
        db.execute("INSERT INTO phone_tests(mode, sid) VALUES ('Trial', 'one')")
        self.assertFalse(phone.respond(db, "one", "3"))
        self.assertTrue(phone.respond(db, "one", "2"))
        self.assertFalse(phone.respond(db, "one", "1"))

    def test_prompts(self):
        for lang in phone.PROMPT:
            root = phone.ET.fromstring(phone.xml(lang, "https://example.com/ivr"))
            self.assertIn(phone.PROMPT[lang], root.find("Gather/Say").text)
