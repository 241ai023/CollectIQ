"""Smart alerts popup dialog and reminder batch dispatcher."""

from __future__ import annotations

from datetime import date
from typing import Any

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from collectiq.core import settings
from collectiq.database import ledger
from collectiq.services.alerts import check, current
from collectiq.ui.insights import grid
from collectiq.utils.formatters import money


def inbox(parent: QWidget, active: list[tuple[str, str, str, int, str]]) -> None:
    """Display active reminders for a selectable preview date and alert history."""
    db = parent.db
    dialog = QDialog(parent)
    dialog.setWindowTitle("CollectIQ • Imported invoice reminders")
    dialog.resize(940, 540)
    box = QVBoxLayout(dialog)
    summary = QLabel()
    box.addWidget(summary)
    box.addWidget(
        QLabel("Call previews are local only. Verify saved balances before contacting anyone.")
    )
    tabs = QTabWidget()
    box.addWidget(tabs)
    controls = QHBoxLayout()
    box.addLayout(controls)
    mark = QPushButton("Mark all history read")
    controls.addWidget(mark)
    voice_button = QPushButton("Voice demo")
    controls.addWidget(voice_button)

    def launch() -> None:
        from collectiq.ui.voice_ui import Studio

        selected = day.date().toPython()
        Studio(dialog, db, list(current(db, selected)), selected).exec()

    voice_button.clicked.connect(launch)
    controls.addStretch()
    controls.addWidget(QLabel("Preview date only"))
    day = QDateEdit(QDate.currentDate())
    day.setCalendarPopup(True)
    controls.addWidget(day)

    def refresh(*_args: Any) -> None:
        while tabs.count():
            old = tabs.widget(0)
            tabs.removeTab(0)
            old.deleteLater()
        records = ledger.get_reminder_log(db)
        rows = list(current(db, day.date().toPython()))
        calls = sum(row[2] == "Call preview" for row in rows)
        summary.setText(
            f"<h2>{len(rows)} alerts &nbsp; / &nbsp; {calls} call previews "
            f"&nbsp; / &nbsp; {len(rows) - calls} popup only</h2>"
        )
        tabs.addTab(
            grid(
                ["Invoice", "Due", "Action", "Balance", "Risk"],
                [[i, d, k, money(b), r] for i, d, k, b, r in rows],
            ),
            "Selected date",
        )
        tabs.addTab(
            grid(
                ["Logged", "Invoice", "Due", "Action", "Balance", "Risk", "Status"],
                [
                    [t, i, d, k, money(b), r, "Read" if s else "New"]
                    for t, i, d, k, b, r, s in records
                ],
            ),
            "History",
        )

    def mark_read() -> None:
        ledger.mark_reminders_read(db)
        refresh()
        tabs.setCurrentIndex(1)

    day.dateChanged.connect(refresh)
    mark.clicked.connect(mark_read)
    refresh()
    dialog.exec()


def run(parent: QWidget, manual: bool = False) -> None:
    """Check reminders for today and show the inbox when triggered or unread."""
    db = parent.db
    active = check(db, date.today())
    if not manual and not settings.prefs(db)["popups"]:
        return
    unshown_keys = ledger.get_unshown_reminder_keys(db)
    fresh = [row for row in active if row[:3] in unshown_keys]
    if fresh:
        ledger.mark_reminders_shown(db, [row[:3] for row in fresh])
    if manual or fresh:
        inbox(parent, active)
