"""Integration tests for PDF extraction, OCR, duplicate handling, ageing, and import dialog."""

import os
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from collectiq.core import paths
from collectiq.database import connection
from collectiq.services import importer


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.db = connection.connect(":memory:")
        importer.setup(self.db)
        self.addCleanup(self.db.close)
        self.rows = importer.extract(paths.get_sample_path("1-month.pdf"))[0]

    def test_ocr(self):
        self.assertEqual(importer.extract(paths.get_sample_path("scan.pdf")), (self.rows, True))

    def test_merge(self):
        for months, size in [(1, 7), (3, 238), (6, 637)]:
            rows, _ = importer.extract(paths.get_sample_path(f"{months}-month.pdf"))
            importer.save(self.db, rows)
            self.assertEqual(self.db.execute("SELECT count(*) FROM report_rows").fetchone()[0], size)
            self.assertEqual(importer.save(self.db, rows), (0, size))

    def test_rollback(self):
        importer.save(self.db, self.rows[-1:])
        self.rows[-1][5] = "1"
        with self.assertRaises(ValueError):
            importer.save(self.db, self.rows)
        self.assertEqual(self.db.execute("SELECT count(*) FROM report_rows").fetchone()[0], 1)

    def test_bands(self):
        today = date.today()
        rows = [
            ("", "", "", "", (today - timedelta(days=n)).isoformat(), 100, 10, "")
            for n in [-1, 0, 30, 31, 60, 61, 90, 91]
        ]
        self.assertEqual(importer.ageing(rows, today), [90, 180, 180, 180, 90])

    def test_import_dialog(self):
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from collectiq import main

        app = main.QApplication.instance() or main.QApplication([])
        parent = main.Window(self.db)
        dialog = main.Importer(parent)
        sample_pdf = str(paths.get_sample_path("1-month.pdf"))
        with patch("collectiq.ui.reports.QFileDialog.getOpenFileName", return_value=(sample_pdf, "")):
            dialog.open_pdf()
        dialog.check()
        self.assertTrue(dialog.save_button.isEnabled())
        with patch("collectiq.ui.reports.QMessageBox.information"):
            dialog.commit()
        self.assertEqual(dialog.table.rowCount(), 7)
        self.assertFalse(dialog.save_button.isEnabled())
        dialog.close()
        parent.close()
        _ = app
