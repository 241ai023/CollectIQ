"""Integration tests for sidebar navigation, interactive charts, and dark mode."""

import os
import unittest
from datetime import date

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QDate, QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from collectiq import main
from collectiq.core import paths, settings
from collectiq.database import connection, ledger
from collectiq.services import importer


class Navigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.rows = importer.extract(paths.get_sample_path("6-month.pdf"))[0]

    def setUp(self):
        self.db = connection.connect(":memory:")
        self.addCleanup(self.db.close)
        ledger.seed(self.db, date(2026, 12, 22))
        importer.setup(self.db)
        importer.save(self.db, self.rows)
        self.w = window = main.Window(self.db)
        window.role = "Admin"
        window.dashboard()
        window.timer.stop()
        window.show()
        self.app.processEvents()
        self.addCleanup(window.close)

    def test_interactive(self):
        view = self.w.pages.widget(0)
        view.anchor.setDate(QDate(2026, 12, 22))
        plot = view.plots[1]
        QTest.mouseClick(plot, Qt.LeftButton, pos=QPoint(110, int(36 + 2.5 * plot.step())))
        self.assertEqual(view.table.rowCount(), 1)
        self.assertEqual(view.table.item(0, 1).text(), "C-100")
        next(btn for btn in view.findChildren(QPushButton) if btn.text() == "Reset filters").click()
        self.assertEqual(view.table.rowCount(), 7)

    def test_navigate(self):
        for index in (1, 2, 3, 4, 0):
            self.w.links[index].click()
            self.assertEqual(self.w.pages.currentIndex(), index)
            self.w.resize(900, 590)
            self.app.processEvents()
            self.assertFalse(self.w.grab().isNull())

    def test_dark(self):
        next(btn for btn in self.w.findChildren(QPushButton) if "Dark mode" in btn.text()).click()
        self.assertTrue(settings.prefs(self.db)["dark"])
        self.assertEqual(self.w.pages.widget(0).table.cellWidget(0, 6).text(), "High")
        self.w.signin()
        self.assertFalse(self.w.timer.isActive())
