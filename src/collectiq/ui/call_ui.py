"""IVR keypad practice and optional Twilio trial self-test dialog."""

from __future__ import annotations

import sqlite3

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from collectiq.database import ledger
from collectiq.services import phone
from collectiq.ui.insights import grid


def keypad(
    parent: QWidget | None,
    db: sqlite3.Connection,
    invoice_id: str,
    lang: str,
    admin: bool,
) -> None:
    """Open the offline IVR simulation dialog (and optional admin trial controls)."""
    phone.setup(db)
    dialog = QDialog(parent)
    dialog.setWindowTitle("CollectIQ • Keypad practice and trial self-test")
    dialog.resize(840, 480)
    box = QVBoxLayout(dialog)
    box.addWidget(QLabel(f"OFFLINE PRACTICE    /    {invoice_id}    /    {lang.upper()}"))
    prompt = QLabel(phone.PROMPT[lang])
    prompt.setWordWrap(True)
    box.addWidget(prompt)
    button_row = QHBoxLayout()
    box.addLayout(button_row)
    table = grid(["UTC", "Invoice", "Mode", "Status", "Response", "Seconds"], [])

    def reload_logs() -> None:
        table.setRowCount(0)
        for row_idx, row in enumerate(ledger.get_phone_tests(db)):
            table.insertRow(row_idx)
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value if value is not None else "—"))
                item.setToolTip(item.text())
                table.setItem(row_idx, col_idx, item)

    def practice(digit: str) -> None:
        state = "Answered" if digit else "No answer"
        ledger.log_phone_test(
            db,
            invoice_id,
            lang,
            "Demo",
            state,
            reply=phone.CHOICES.get(digit, ""),
        )
        reload_logs()

    for digit, title in [("1", "1 · Commitment"), ("2", "2 · Callback"), ("", "No answer")]:
        btn = QPushButton(title)
        btn.clicked.connect(lambda _checked=False, d=digit: practice(d))
        button_row.addWidget(btn)

    box.addWidget(
        QLabel(
            "Responses never change paid balances. "
            "Trial calls use a generic script with no invoice details."
        )
    )
    box.addWidget(table)
    reload_logs()

    if admin:
        try:
            settings = phone.config()
        except ValueError:
            box.addWidget(
                QLabel(
                    "Trial off · See docs/TELEPHONY.md for optional setup. "
                    "No calls or credentials needed for practice."
                )
            )
        else:
            consent = QCheckBox(
                f"I verified my own number ending {settings[3][-4:]} "
                "and checked remaining free minutes."
            )
            box.addWidget(consent)
            call_button = QPushButton("Place one real trial call")
            call_button.setEnabled(False)
            consent.toggled.connect(call_button.setEnabled)
            box.addWidget(call_button)
            sync_button = QPushButton("Refresh last trial status")
            box.addWidget(sync_button)

            def send() -> None:
                consent.setChecked(False)
                answer = QMessageBox.question(
                    dialog,
                    "Real phone call",
                    "Call your verified trial phone now? This uses trial minutes.",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    return
                try:
                    result = phone.dial(phone.client(), settings, lang)
                    ledger.log_phone_test(
                        db,
                        "Self-test",
                        lang,
                        "Trial",
                        result.status,
                        sid=result.sid,
                    )
                    reload_logs()
                except Exception:
                    QMessageBox.warning(
                        dialog,
                        "Trial",
                        "Call not confirmed. Check account type, routing and Twilio logs before retrying.",
                    )

            def refresh() -> None:
                last_sid = ledger.get_last_trial_sid(db)
                if not last_sid:
                    return
                try:
                    call_obj = phone.client().calls(last_sid).fetch()
                    ledger.update_phone_test_status(db, last_sid, call_obj.status, call_obj.duration)
                    reload_logs()
                except Exception:
                    QMessageBox.warning(
                        dialog,
                        "Trial",
                        "Could not refresh. Check connection and trial settings.",
                    )

            call_button.clicked.connect(send)
            sync_button.clicked.connect(refresh)

    dialog.exec()
