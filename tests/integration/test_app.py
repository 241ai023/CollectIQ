"""Integration tests for synthetic seeding, demo queue, RBAC auth, and sign-in UI."""

import os
import unittest
from datetime import date, timedelta

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from collectiq import main
from collectiq.core import authentication
from collectiq.database import connection, ledger

app = main.QApplication.instance() or main.QApplication([])
app.setStyleSheet(main.STYLE)


class Tests(unittest.TestCase):
    def setUp(self):
        self.db = connection.connect(":memory:")
        self.addCleanup(self.db.close)
        self.day = date.today()
        ledger.seed(self.db, self.day)

    def test_scenario(self):
        ledger.seed(self.db, self.day)
        rows = list(ledger.queue(self.db, self.day))
        self.assertEqual([r[4] for r in rows], [2, 2, 2, 6, 7, 7, 8])
        self.assertEqual(
            [r[0] for r in rows if r[5] == "Call preview"],
            ["Trader A", "Trader B", "Trader C"],
        )
        self.assertNotEqual(rows[1][2], rows[1][-1])
        self.assertEqual(sum(r[3] for r in rows), 360000)
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM balances WHERE remaining=0").fetchone()[0],
            630,
        )

    def test_payment(self):
        self.db.execute(
            "INSERT INTO payments VALUES ('A-100', ?, 50000)",
            (self.day.isoformat(),),
        )
        self.assertEqual(len(list(ledger.queue(self.db, self.day))), 6)

    def test_dates(self):
        rows = ledger.queue(self.db, self.day + timedelta(days=4))
        self.assertEqual([r[0] for r in rows if r[5] == "Call preview"], ["Trader D"])

    def test_roles(self):
        authentication.register(self.db, "admin", "example12345")
        with self.assertRaises(ValueError):
            authentication.login(self.db, "admin", "bad")
        authentication.register(
            self.db,
            "staff",
            "example12345",
            authentication.login(self.db, "admin", "example12345"),
        )
        with self.assertRaises(PermissionError):
            authentication.register(
                self.db,
                "other",
                "example12345",
                authentication.login(self.db, "staff", "example12345"),
            )

    def test_ui(self):
        window = main.Window(self.db)
        window.show()
        window.user.setText("test")
        window.password.setText("onlyfortest")
        window.submit.click()
        app.processEvents()
        self.assertEqual(window.role, "Admin")
        self.assertEqual(window.table.rowCount(), 7)
        self.assertEqual(window.table.item(2, 5).text(), "Call preview")
        window.close()
