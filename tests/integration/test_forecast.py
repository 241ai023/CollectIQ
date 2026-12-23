"""Integration tests for AI payment forecasting and history leakage prevention."""

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from collectiq import main
from collectiq.ai import forecast
from collectiq.core import paths
from collectiq.database import connection
from collectiq.services import importer
from collectiq.ui.insights import Insights


class ForecastTests(unittest.TestCase):
    def test_saved(self):
        app = main.QApplication.instance() or main.QApplication([])
        db = connection.connect(":memory:")
        self.addCleanup(db.close)
        parent = main.Window(db)
        self.assertFalse(Insights(parent).results)
        importer.save(db, importer.extract(paths.get_sample_path("6-month.pdf"))[0])
        dialog = Insights(parent)
        self.assertEqual(len(dialog.results), 7)
        for row in dialog.results:
            self.assertIn(row[5], ["Low", "Medium", "High"])
        dialog.close()
        parent.close()
        _ = app

    def test_no_future(self):
        rows = importer.validate(importer.extract(paths.get_sample_path("1-month.pdf"))[0])
        self.assertEqual(forecast.predict(rows)[0][1], "Insufficient history")
        late = list(rows[0])
        late[6:] = [late[5], "2026-12-20"]
        self.assertFalse(forecast.history([late], rows[0]))
