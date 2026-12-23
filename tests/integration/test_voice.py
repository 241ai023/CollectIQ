"""Integration tests for multilingual reminder scripts, eSpeak synthesis, and voice UI."""

import os
import sqlite3
import subprocess
import sys
import unittest
from datetime import date

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QComboBox, QTextBrowser

from collectiq.core import paths
from collectiq.services import alerts, importer
from collectiq.services.voice import LANG, script
from collectiq.ui.voice_ui import Studio, candidates


class AudioTests(unittest.TestCase):
    def test_scripts(self):
        for lang in LANG.values():
            text = script(lang, "B", 60000, "2026-12-24", True, "Medium")
            self.assertIn("60000", text)
            self.assertNotEqual(text, script(lang, "B", 60000, "2026-12-24", False, "Medium"))

    def test_audio(self):
        for lang in LANG.values():
            subprocess.check_call(
                [
                    sys.executable,
                    "-c",
                    (
                        "import io, wave; "
                        "from collectiq.services import voice; "
                        f"data=voice.render('{lang}', voice.script('{lang}','C',80000,'2026-12-24',False,'High')); "
                        "w=wave.open(io.BytesIO(data)); "
                        "assert w.getnframes()>w.getframerate()*3 and any(w.readframes(w.getnframes()))"
                    ),
                ]
            )

    def test_dialog(self):
        app = QApplication.instance() or QApplication([])
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        importer.setup(db)
        importer.save(db, importer.extract(paths.get_sample_path("1-month.pdf"))[0])
        day = date(2026, 12, 22)
        rows = alerts.check(db, day)
        self.assertEqual(len(candidates(rows)), 3)
        dialog = Studio(None, db, rows, day)
        inv, lang = dialog.findChildren(QComboBox)
        inv.setCurrentIndex(1)
        lang.setCurrentIndex(1)
        self.assertIn("திருத்தப்பட்ட", dialog.findChild(QTextBrowser).toPlainText())
        dialog.close()
        _ = app
