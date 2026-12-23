"""Integration tests for smart alert staging, deduplication, and popup inbox."""

import os
import sqlite3
import unittest
from datetime import date

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QTimer

from collectiq import main
from collectiq.core import paths
from collectiq.services import alerts, importer
from collectiq.ui import inbox


class Alerts(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        importer.setup(self.db)
        importer.save(self.db, importer.extract(paths.get_sample_path("1-month.pdf"))[0])
        self.day = date(2026, 12, 22)

    def test_repeat(self):
        for _ in range(2):
            rows = alerts.check(self.db, self.day)
            self.assertEqual(len(rows), 7)
            self.assertEqual(
                {r[0] for r in rows if r[2] == "Call preview"},
                {"A-100", "B-100", "C-100"},
            )
        self.assertEqual(self.db.execute("SELECT count(*) FROM reminder_log").fetchone()[0], 7)

    def test_payment_revision(self):
        alerts.check(self.db, self.day)
        with self.db:
            self.db.execute("UPDATE report_rows SET paid=amount, paid_on='2026-12-22' WHERE trader='A'")
            self.db.execute("UPDATE report_rows SET due='2026-12-30' WHERE trader='B'")
        rows = alerts.check(self.db, self.day)
        self.assertEqual(len(rows), 6)
        self.assertEqual([r[0] for r in rows if r[2] == "Call preview"], ["C-100"])

    def test_limits(self):
        self.assertEqual(
            [alerts.stage(n) for n in [-31, -8, -1, 0, 9]],
            ["Critical overdue", "Urgent overdue", "Overdue", "Due today", None],
        )
        self.assertEqual(alerts.stage(14, True), "High risk")

    def test_popup(self):
        self.db.execute("CREATE TABLE users(name TEXT)")
        app = main.QApplication.instance() or main.QApplication([])
        window = main.Window(self.db)
        QTimer.singleShot(100, lambda: app.activeModalWidget().accept())
        inbox.run(window, True)
        self.assertFalse(
            self.db.execute("SELECT count(*) FROM reminder_log WHERE shown=0").fetchone()[0]
        )
        window.close()
