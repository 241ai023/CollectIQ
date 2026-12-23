"""Reports export, model version management, preferences, and backup/restore dialog."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from collectiq.ai import versions
from collectiq.core import settings
from collectiq.core.config import VOICE_MODES
from collectiq.database import backup as db_backup
from collectiq.database import connection, ledger
from collectiq.services import exports, importer
from collectiq.services.voice import LANG
from collectiq.utils.validators import validate_risk_thresholds


class Center(QDialog):
    """Tabbed dialog for exporting reports and (for Admins) managing model, settings, backups."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        db = parent.db
        importer.setup(db)
        prefs = settings.prefs(db)
        self.setWindowTitle("CollectIQ • Reports and settings")
        self.resize(760, 490)
        box = QVBoxLayout(self)
        box.addWidget(QLabel("<h2>Imported invoices &nbsp; / &nbsp; Reports and settings</h2>"))
        tabs = QTabWidget()
        box.addWidget(tabs)
        status = QLabel("Local files only. Keep exports and backups private.")
        status.setWordWrap(True)
        box.addWidget(status)

        def add_page(name: str) -> QFormLayout:
            widget = QWidget()
            tabs.addTab(widget, name)
            layout = QFormLayout(widget)
            layout.setVerticalSpacing(12)
            return layout

        def add_button(layout: QFormLayout, title: str, action: Callable[[], None]) -> None:
            btn = QPushButton(title)
            btn.setAutoDefault(False)
            layout.addRow(btn)

            def execute() -> None:
                QApplication.setOverrideCursor(Qt.WaitCursor)
                try:
                    action()
                except Exception as exc:
                    QMessageBox.warning(self, "CollectIQ", str(exc))
                finally:
                    QApplication.restoreOverrideCursor()

            btn.clicked.connect(execute)

        def add_choices(
            layout: QFormLayout,
            label: str,
            values: Sequence[str],
            default: int = 0,
        ) -> QComboBox:
            combo = QComboBox()
            combo.addItems(list(values))
            combo.setCurrentIndex(default)
            layout.addRow(label, combo)
            return combo

        # --- Reports tab (available to both Admin and Executive) ---
        reports_tab = add_page("Reports")
        day = QDateEdit(QDate.currentDate())
        day.setCalendarPopup(True)
        day.setDisplayFormat("dd MMM yyyy")
        reports_tab.addRow("Ageing and forecast start", day)
        report_choice = add_choices(
            reports_tab,
            "Report",
            ["All reports", *exports.tables(db, day.date().toPython())],
        )
        fmt_choice = add_choices(
            reports_tab,
            "Format",
            ["Excel (.xlsx)", "PDF (.pdf)", "CSV (.csv)"],
        )
        reports_tab.addRow(
            QLabel("All reports combines nine sections in PDF or Excel. Choose one section for CSV.")
        )

        def write_export() -> None:
            ext = ["xlsx", "pdf", "csv"][fmt_choice.currentIndex()]
            name = report_choice.currentText()
            if ext == "csv" and name == "All reports":
                raise ValueError("Select one report for CSV.")
            path = QFileDialog.getSaveFileName(
                self,
                "Export",
                f"CollectIQ-{name}.{ext}",
                f"{ext.upper()} (*.{ext})",
            )[0]
            if not path:
                return
            if not path.lower().endswith("." + ext):
                raise ValueError("Use the selected file extension.")
            with tempfile.TemporaryDirectory(dir=Path(path).parent) as temp:
                dest = Path(temp) / f"report.{ext}"
                exports.export(db, day.date().toPython(), dest, name)
                os.replace(dest, path)
            status.setText("Saved " + path)

        add_button(reports_tab, "Export report", write_export)
        if parent.role != "Admin":
            return

        # --- Model versions tab (Admin only) ---
        model_tab = add_page("Model versions")
        model_tab.addRow(
            QLabel(
                "Fine-tunes delay and late-risk outputs. "
                "LSTM layers and first-payment estimates stay fixed."
            )
        )
        version_choice = add_choices(model_tab, "Version", [])
        note = QLabel()
        note.setWordWrap(True)
        model_tab.addRow(note)

        def describe_version() -> None:
            version_id = version_choice.currentData()
            if not version_id:
                note.setText(
                    "Original synthetic model. See AI predictions → Model evaluation for original results."
                )
                return
            data = json.loads(ledger.get_model_build_stats(db, version_id))

            def format_metrics(key: str) -> str:
                delay_mae, accuracy, brier = data[key]
                return f"{delay_mae:.4f} days &nbsp; / &nbsp; {accuracy:.2%} &nbsp; / &nbsp; {brier:.4f}"

            note.setText(
                f"Training / validation / test &nbsp; {data['counts']}<br>"
                "<b>Delay MAE / late accuracy / Brier score</b><br>"
                f"Previous v{data['source']} &nbsp; {format_metrics('before')}<br>"
                f"Candidate v{version_id} &nbsp; {format_metrics('after')}<br>"
                "Scores use the same chronological sample. Reused data cannot establish real-world accuracy."
            )

        def load_versions(selected: Any) -> None:
            active = settings.prefs(db)["active"]
            version_choice.clear()
            for version_id, stamp in [(0, "Original")] + ledger.list_model_builds(db):
                suffix = "    • Active" if version_id == active else ""
                version_choice.addItem(f"v{version_id}    {stamp}{suffix}", version_id)
            version_choice.setCurrentIndex(version_choice.findData(selected))
            describe_version()

        version_choice.currentIndexChanged.connect(describe_version)
        load_versions(prefs["active"])

        def retrain_candidate() -> None:
            src_version = settings.prefs(db)["active"]
            rows = ledger.get_report_rows(db, order_by="none")
            result = versions.train(rows, versions.weights(db, src_version), src_version)
            version_id = versions.record(db, result)
            load_versions(version_id)
            status.setText("Saved candidate. The active model has not changed.")

        def activate_version() -> None:
            version_id = version_choice.currentData()
            answer = QMessageBox.question(
                self,
                "Change predictions",
                f"Use v{version_id} for predictions, alerts and reports?",
            )
            if answer == QMessageBox.Yes:
                settings.save(db, active=version_id)
                load_versions(version_id)
                status.setText(f"Active model v{version_id}")

        add_button(model_tab, "Retrain outputs on saved settlements", retrain_candidate)
        add_button(model_tab, "Activate selected version / roll back", activate_version)

        # --- Preferences tab (Admin only) ---
        prefs_tab = add_page("Preferences")

        def add_percent_spin(label: str, key: str) -> QSpinBox:
            spin = QSpinBox()
            spin.setRange(1, 99)
            spin.setSuffix("%")
            spin.setValue(prefs[key])
            prefs_tab.addRow(label, spin)
            return spin

        low_spin = add_percent_spin("Low risk up to", "low")
        medium_spin = add_percent_spin("Medium risk up to", "medium")
        popup_check = QCheckBox("Automatic popup reminders while signed in")
        popup_check.setChecked(prefs["popups"])
        prefs_tab.addRow(popup_check)
        lang_choice = add_choices(prefs_tab, "Default language", list(LANG), prefs["language"])
        voice_choice = add_choices(prefs_tab, "Default playback", VOICE_MODES, prefs["voice"])

        def apply_preferences() -> None:
            validate_risk_thresholds(low_spin.value(), medium_spin.value())
            settings.save(
                db,
                low=low_spin.value(),
                medium=medium_spin.value(),
                popups=popup_check.isChecked(),
                language=lang_choice.currentIndex(),
                voice=voice_choice.currentIndex(),
            )
            status.setText("Shared preferences saved. Reopen other windows to see changes.")

        add_button(prefs_tab, "Save preferences", apply_preferences)

        # --- Backup and restore tab (Admin only) ---
        storage_tab = add_page("Backup and restore")
        storage_tab.addRow(
            QLabel(
                "Backups include local accounts, imported data, voice history, "
                "settings and model versions."
            )
        )

        def create_backup() -> None:
            default_name = datetime.now().strftime("CollectIQ-%Y%m%d-%H%M%S.sqlite")
            path = QFileDialog.getSaveFileName(
                self,
                "Create new backup",
                default_name,
                "SQLite (*.sqlite)",
            )[0]
            if path:
                db_backup.backup(db, path)
                status.setText("Backup saved to " + path)

        def restore_backup() -> None:
            path = QFileDialog.getOpenFileName(
                self,
                "Select trusted v0.8 backup",
                "",
                "SQLite (*.sqlite)",
            )[0]
            if not path:
                return
            original = connection.get_database_file(db)
            if original.resolve() == Path(path).resolve():
                raise ValueError("Choose a separate backup file.")
            safety_copy = original.with_name(
                datetime.now().strftime("before-restore-%Y%m%d-%H%M%S.sqlite")
            )
            answer = QMessageBox.question(
                self,
                "Replace database?",
                "Replace all accounts and records and sign out? Use only your own trusted backup. "
                f"Current database will be copied to {safety_copy}",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
            db_backup.backup(db, safety_copy)
            db_backup.restore(
                db,
                path,
                weights_validator=lambda src: versions.weights(src, settings.prefs(src)["active"]),
            )
            self.accept()
            parent.signin()

        add_button(storage_tab, "Create new backup", create_backup)
        add_button(storage_tab, "Restore trusted backup", restore_backup)
