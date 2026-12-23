"""Integration tests for exports, model retraining/rollback, backups, and roles."""

import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import openpyxl
import pdfplumber
from PySide6.QtWidgets import QTabWidget

from collectiq import main
from collectiq.ai import forecast, versions
from collectiq.core import authentication, paths, settings
from collectiq.database import backup as db_backup
from collectiq.database import connection
from collectiq.services import exports, importer
from collectiq.ui.center import Center


class CenterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = importer.extract(paths.get_sample_path("6-month.pdf"))[0]

    def setUp(self):
        self.db = db = connection.connect(":memory:")
        self.addCleanup(db.close)
        importer.setup(db)
        importer.save(db, self.rows)
        settings.setup(db)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def test_exports(self):
        for ext in ("xlsx", "pdf", "csv"):
            output = self.folder / f"out.{ext}"
            exports.export(
                self.db,
                date(2026, 12, 22),
                output,
                "Invoices" if ext == "csv" else "All reports",
            )
        wb = openpyxl.load_workbook(self.folder / "out.xlsx")
        self.assertEqual(len(wb.sheetnames), 9)
        self.assertEqual(wb["Invoices"].max_row, 639)
        self.assertEqual(wb["Ageing"]["B3"].value, 360000)
        self.assertEqual(len((self.folder / "out.csv").read_text(encoding="utf-8-sig").splitlines()), 638)
        with pdfplumber.open(self.folder / "out.pdf") as pdf:
            self.assertIn("Invoices", pdf.pages[0].extract_text())
            self.assertIn("Model comparisons", pdf.pages[-1].extract_text())

    def test_versions(self):
        db = self.db
        rows = db.execute("SELECT * FROM report_rows").fetchall()
        baseline = forecast.predict(rows, db)
        result = versions.train(rows, versions.weights(db, 0), 0)
        self.assertEqual(result[1]["counts"], [312, 49, 98])
        version_id = versions.record(db, result)
        self.assertEqual(settings.prefs(db)["active"], 0)
        settings.save(db, active=version_id, low=50)
        self.assertEqual(forecast.predict(rows, db)[1][5], "Low")
        settings.save(db, active=0, low=30)
        self.assertEqual(baseline, forecast.predict(rows, db))
        with self.assertRaises(ValueError):
            versions.train([], versions.weights(db, 0), 0)

    def test_backup(self):
        db = self.db
        authentication.register(db, "admin", "samplepass88")
        settings.save(db, voice=1)
        target = self.folder / "backup.sqlite"
        db_backup.backup(db, target)
        settings.save(db, voice=0)
        db_backup.restore(db, target)
        self.assertEqual(settings.prefs(db)["voice"], 1)
        with self.assertRaises(FileExistsError):
            db_backup.backup(db, target)

    def test_roles(self):
        app = main.QApplication.instance() or main.QApplication([])
        window = main.Window(self.db)
        for role, expected_tabs in [("Admin", 4), ("Executive", 1)]:
            window.role = role
            dialog = Center(window)
            self.assertEqual(dialog.findChild(QTabWidget).count(), expected_tabs)
            dialog.close()
        window.close()
        _ = app
