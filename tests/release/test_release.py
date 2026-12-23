"""Release tests verifying packaged audio worker request handling."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from collectiq import launcher


class ReleaseTests(unittest.TestCase):
    def test_voice_worker(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            job = path / "request.json"
            payload = ["ta", "வணக்கம்", "Windows", ""]
            job.write_text(json.dumps(payload), encoding="utf-8")
            with (
                patch.dict(sys.modules, {"winsound": Mock()}),
                patch("collectiq.services.voice.play", return_value="Windows completed") as play,
            ):
                self.assertEqual(launcher.audio(folder), 0)
                self.assertEqual(play.call_args.args[:4], tuple(payload))
                self.assertFalse(job.exists())
                self.assertEqual((path / "response.txt").read_text(), "Windows completed")

    def test_broken_request(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(launcher.audio(folder), 1)
