"""Offline voice reminder studio dialog."""

from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import Any, Sequence

from PySide6.QtCore import QProcess
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from collectiq.core import paths, settings
from collectiq.core.config import VOICE_MODES
from collectiq.database import ledger
from collectiq.database.schema import ensure_audio_tables
from collectiq.services.voice import LANG, script
from collectiq.ui.insights import grid
from collectiq.utils.formatters import money


def candidates(
    rows: Sequence[tuple[str, str, str, int, str]],
) -> list[tuple[str, str, str, int, str]]:
    """Filter reminders eligible for voice preview (``Call preview`` stage)."""
    return [row for row in rows if row[2] == "Call preview"]


class Studio(QDialog):
    """Dialog for previewing scripts, playing local audio, and opening IVR practice."""

    def __init__(
        self,
        parent: QWidget | None,
        db: sqlite3.Connection,
        rows: Sequence[tuple[str, str, str, int, str]],
        day: date,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("CollectIQ • Offline voice demo")
        self.resize(820, 540)
        ensure_audio_tables(db)
        self.job: tempfile.TemporaryDirectory[str] | None = None
        self.start_time = 0.0
        self.stopped = False

        box = QVBoxLayout(self)
        box.addWidget(
            QLabel(f"<h2>Voice reminders · {day}</h2>Local speakers only. No telephone connection.")
        )
        line = QHBoxLayout()
        box.addLayout(line)
        invoice = QComboBox()
        language = QComboBox()
        language.addItems(list(LANG))
        for inv, due, _kind, amount, band in candidates(rows):
            invoice.addItem(f"{inv}   /   {money(amount)}   /   {due}", (inv, due, amount, band))
        line.addWidget(invoice, 2)
        line.addWidget(language, 1)

        options = QHBoxLayout()
        box.addLayout(options)
        modes = QButtonGroup(self)
        for index, title in enumerate(VOICE_MODES):
            option = QRadioButton(title)
            modes.addButton(option, index)
            options.addWidget(option)

        defaults = settings.prefs(db)
        modes.button(defaults["voice"]).setChecked(True)
        language.setCurrentIndex(defaults["language"])

        keypad_button = QPushButton("IVR / Trial")
        keypad_button.setEnabled(bool(invoice.count()))
        options.addWidget(keypad_button)

        def open_keys() -> None:
            from collectiq.ui.call_ui import keypad as launch_keypad

            owner = parent.parent() if parent is not None else None
            is_admin = getattr(owner, "role", None) == "Admin"
            launch_keypad(self, db, invoice.currentData()[0], LANG[language.currentText()], is_admin)

        keypad_button.clicked.connect(open_keys)

        preview = QTextBrowser()
        preview.setStyleSheet("font-size:17px;padding:8px")
        box.addWidget(preview)

        buttons = QHBoxLayout()
        box.addLayout(buttons)
        play_button = QPushButton("Play demo")
        stop_button = QPushButton("Stop")
        status = QLabel("Ready")
        status.setWordWrap(True)
        buttons.addWidget(play_button)
        buttons.addWidget(stop_button)
        buttons.addWidget(status, 1)

        box.addWidget(QLabel("Recent local playback · most recent first"))
        history = grid(["Local time", "Preview date", "Invoice", "Language", "Result", "Seconds"], [])
        history.horizontalHeader().setMinimumSectionSize(94)
        box.addWidget(history)

        proc = QProcess(self)
        self.running = False

        def load_log() -> None:
            history.setRowCount(0)
            for row_idx, row in enumerate(ledger.get_audio_demo_history(db)):
                history.insertRow(row_idx)
                for col_idx, value in enumerate(row):
                    item = QTableWidgetItem(str(value))
                    item.setToolTip(str(value))
                    history.setItem(row_idx, col_idx, item)

        def update_script(*_args: Any) -> None:
            if not invoice.count():
                preview.setPlainText("No invoices due in two days for this preview date.")
                return
            inv, due, amount, band = invoice.currentData()
            trader, original = ledger.get_trader_and_original_due(db, inv)
            preview.setPlainText(
                script(LANG[language.currentText()], trader, amount, due, original != due, band)
            )

        def set_busy(value: bool) -> None:
            self.running = value
            for btn in modes.buttons():
                btn.setEnabled(not value)
            has_invoice = bool(invoice.count())
            keypad_button.setEnabled(not value and has_invoice)
            stop_button.setEnabled(value)
            play_button.setEnabled(not value and has_invoice)
            invoice.setEnabled(not value)
            language.setEnabled(not value)

        def finish(code: int, *_args: Any) -> None:
            if not self.running:
                return
            info = bytes(proc.readAllStandardOutput()).decode("utf-8", "replace").strip()
            if self.job is not None:
                response = Path(self.job.name) / "response.txt"
                if response.exists():
                    info = response.read_text(encoding="utf-8")
                self.job.cleanup()
                self.job = None
            result = "Stopped" if self.stopped else "Completed" if code == 0 else "Failed"
            is_windows_fallback = (
                result == "Completed"
                and info.endswith("Offline playback completed")
                and modes.checkedButton().text() == "Windows"
            )
            if is_windows_fallback:
                result = "Fallback"
            elapsed = round(time.monotonic() - self.start_time, 1)
            ledger.log_audio_demo(
                db,
                str(day),
                invoice.currentData()[0],
                language.currentText(),
                result,
                elapsed,
            )
            set_busy(False)
            status.setText(
                "Stopped" if self.stopped else info or "Could not start playback. Run Start.bat."
            )
            load_log()

        def start() -> None:
            mode = modes.checkedButton().text()
            custom = ""
            if mode == "Recording":
                custom = QFileDialog.getOpenFileName(
                    self,
                    "Choose matching spoken reminder",
                    "",
                    "PCM audio (*.wav)",
                )[0]
                if not custom:
                    return
            self.start_time = time.monotonic()
            self.stopped = False
            set_busy(True)
            status.setText("Preparing and playing local audio…")
            payload = json.dumps(
                [LANG[language.currentText()], preview.toPlainText(), mode, custom]
            ).encode()
            if paths.is_frozen():
                self.job = tempfile.TemporaryDirectory()
                (Path(self.job.name) / "request.json").write_bytes(payload)
                proc.start(sys.executable, ["--audio", self.job.name])
            else:
                proc.start(sys.executable, ["-m", "collectiq.services.voice"])
            if not proc.waitForStarted(2500):
                finish(1)
                return
            if not paths.is_frozen():
                proc.write(payload)
            proc.closeWriteChannel()

        def halt(*_args: Any) -> None:
            if self.running:
                self.stopped = True
                proc.kill()
                proc.waitForFinished(2000)

        proc.finished.connect(finish)
        self.finished.connect(halt)
        play_button.clicked.connect(start)
        stop_button.clicked.connect(halt)
        invoice.currentIndexChanged.connect(update_script)
        language.currentIndexChanged.connect(update_script)
        set_busy(False)
        load_log()
        update_script()
