"""PDF report review, validation, ageing preview, and batch import dialog."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from collectiq.database import ledger
from collectiq.services import importer


class Importer(QDialog):
    """Interactive dialog for importing digital or OCR-scanned debtor report PDFs."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.db = parent.db
        importer.setup(self.db)
        self.setWindowTitle("CollectIQ • Imported reports")
        self.resize(990, 620)
        box = QVBoxLayout(self)
        box.addWidget(QLabel("Report workspace   /   Separate from the demo queue   •   Whole rupees"))
        self.info = QLabel()
        box.addWidget(self.info)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(importer.HEAD)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        box.addWidget(self.table)
        self.stats = QLabel()
        self.stats.setWordWrap(True)
        box.addWidget(self.stats)
        self.preview = False
        self.saved_error = ""

        actions = [
            ("Open PDF for review", self.open_pdf),
            ("Validate and calculate ageing", self.check),
            ("Save reviewed rows", self.commit),
            ("Discard preview and show saved invoices", self.saved),
        ]
        for text, callback in actions:
            btn = QPushButton(text)
            btn.clicked.connect(callback)
            box.addWidget(btn)
            if callback == self.commit:
                self.save_button = btn

        self.saved()
        self.table.itemChanged.connect(self.changed)

    def changed(self) -> None:
        """Disable saving until edited preview rows are re-validated."""
        self.stats.setText("Edited • Recalculate ageing before saving.")
        self.save_button.setEnabled(False)

    def display(self, rows: list, preview: bool) -> None:
        """Populate the table with either editable preview rows or saved records."""
        self.preview = preview
        table = self.table
        table.blockSignals(True)
        table.setRowCount(len(rows))
        for row_idx, row in enumerate(rows):
            for col_idx, value in enumerate(row):
                item = QTableWidgetItem(str(value))
                if not preview:
                    item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                table.setItem(row_idx, col_idx, item)
        table.blockSignals(False)
        self.save_button.setEnabled(False)
        self.stats.setText("Review all values, then validate." if preview else "")
        if not preview:
            self.check()

    def saved(self) -> None:
        """Reload persisted invoice rows from SQLite."""
        rows = ledger.get_report_rows(self.db, order_by="issued DESC, invoice")
        self.info.setText(f"Saved invoices  •  {len(rows)}")
        self.display(rows, False)

    def open_pdf(self) -> None:
        """Prompt for a PDF file, extract rows (with OCR fallback), and preview them."""
        path, _ = QFileDialog.getOpenFileName(self, "Select debtor report", "", "PDF (*.pdf)")
        if not path:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            rows, is_scan = importer.extract(path)
        except Exception as error:
            self.info.setText("Import failed • " + str(error)[:110])
            self.saved_error = str(error)
            self.display([], False)
            return
        finally:
            QApplication.restoreOverrideCursor()
        source_label = "OCR • Verify every cell against source" if is_scan else "Digital PDF"
        self.info.setText(f"{source_label}  /  {len(rows)} rows  •  Double-click to edit")
        self.display(rows, True)

    def rows(self) -> list[list[str]]:
        """Read all current table cells as string rows."""
        return [
            [self.table.item(row_idx, col_idx).text() for col_idx in range(8)]
            for row_idx in range(self.table.rowCount())
        ]

    def check(self) -> None:
        """Validate current rows and display overdue ageing totals."""
        try:
            records = importer.validate(self.rows())
            sums = importer.ageing(records, date.today())
            self.stats.setText(
                "   |   ".join(f"{band} ₹{total:,}" for band, total in zip(importer.BANDS, sums))
            )
            self.save_button.setEnabled(self.preview and bool(records))
        except ValueError as error:
            self.stats.setText(str(error))
            self.save_button.setEnabled(False)

    def commit(self) -> None:
        """Persist validated preview rows atomically, skipping exact duplicates."""
        try:
            count, skipped = importer.save(self.db, self.rows())
        except ValueError as error:
            QMessageBox.warning(self, "Import", str(error))
            return
        self.saved()
        QMessageBox.information(self, "Saved", f"{count} added • {skipped} duplicates skipped")
