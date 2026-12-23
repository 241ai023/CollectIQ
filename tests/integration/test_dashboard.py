"""Integration tests for dashboard portfolio calculations and filter controls."""

import os
import unittest
from datetime import date

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit

from collectiq.ai import forecast
from collectiq.core import paths
from collectiq.services import importer
from collectiq.ui.dashboard import Overview, portfolio
from collectiq.ui.insights import grid
from collectiq.utils.formatters import money


class DashboardTests(unittest.TestCase):
    def test_sample(self):
        rows = importer.validate(importer.extract(paths.get_sample_path("6-month.pdf"))[0])
        results = forecast.predict(rows)
        queue, cash, ageing = portfolio(rows, results, date(2026, 12, 22))
        self.assertEqual([r[0] for r in queue[:2]], ["C", "E"])
        self.assertEqual(money(sum(ageing)), "₹3,60,000")
        self.assertEqual(sum(cash), 360000)
        app = QApplication.instance() or QApplication([])
        view = Overview(rows, results, grid)
        view.findChild(QComboBox).setCurrentIndex(1)
        self.assertEqual(view.table.rowCount(), 2)
        view.findChild(QLineEdit).setText("E-100")
        self.assertEqual(view.table.rowCount(), 1)
        _ = app

    def test_window(self):
        rows = [("A", "A1", "", "", "2026-12-22", 100, 40, "")]
        for day, amount in [
            ("2026-12-21", 0),
            ("2026-12-22", 60),
            ("2027-01-20", 60),
            ("2027-01-21", 0),
        ]:
            queue, cash, _ageing = portfolio(
                rows,
                [["A1", "0", day, "", "50%", "Medium"]],
                date(2026, 12, 22),
            )
            self.assertEqual(sum(cash), amount)
            self.assertEqual(queue[0][-1], 30)
