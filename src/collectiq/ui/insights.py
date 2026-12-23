"""Analysis tabs dialog providing Overview, Forecasts, Trader History, and Evaluation."""

from __future__ import annotations

from typing import Any, Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from collectiq.ai.evaluation import load_reference_metrics
from collectiq.ai.forecast import compute_trader_stats, predict
from collectiq.core import settings
from collectiq.database import ledger
from collectiq.ui.dashboard import Overview

_RISK_BAR_COLORS = {
    "Low": "#9de3ce",
    "Medium": "#ffda86",
    "High": "#ffafa4",
}


def grid(headers: Sequence[str], rows: Sequence[Sequence[Any]]) -> QTableWidget:
    """Create a read-only, center-aligned stretch table widget."""
    table = QTableWidget(len(rows), len(headers))
    table.setHorizontalHeaderLabels(list(headers))
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().hide()
    table.setShowGrid(False)
    table.setSelectionBehavior(QAbstractItemView.SelectRows)
    table.horizontalHeader().setMinimumSectionSize(88)
    table.verticalHeader().setDefaultSectionSize(41)
    for row_idx, row in enumerate(rows):
        for col_idx, value in enumerate(row):
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignCenter)
            table.setItem(row_idx, col_idx, item)
    return table


class Insights(QDialog):
    """Container dialog hosting the four analysis tabs consumed by the main window."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle("CollectIQ • Payment analysis")
        self.resize(1080, 590)
        box = QVBoxLayout(self)

        rows = ledger.get_report_rows(parent.db, order_by="invoice")
        active_version = settings.prefs(parent.db)["active"]
        box.addWidget(
            QLabel(
                "CollectIQ    /    IMPORTED INVOICES     •     SYNTHETIC BASE   •   "
                f"MODEL v{active_version}"
            )
        )
        self.results = predict(rows, parent.db)
        box.addWidget(
            QLabel(
                f"{len(rows)} saved   /   {len(self.results)} open    •    "
                "Estimates at invoice issue, using six earlier settlements"
            )
        )
        if not self.results or any(item[1] == "Insufficient history" for item in self.results):
            box.addWidget(
                QLabel("Import and save samples/6-month.pdf in PDF & ageing to load full history.")
            )

        tabs = QTabWidget()
        box.addWidget(tabs)
        tabs.addTab(Overview(rows, self.results, grid), "Overview")

        forecast_table = grid(
            [
                "Invoice", "Delay (days)", "Settlement", "First receipt",
                "Late risk", "Band", "Recent six", "Mean delay",
            ],
            self.results,
        )
        tabs.addTab(forecast_table, "Forecasts")
        for row_idx, row in enumerate(self.results):
            if row[4] != "—":
                bar = QProgressBar()
                bar.setRange(0, 1000)
                bar.setValue(round(float(row[4][:-1]) * 10))
                bar.setFormat(row[4])
                bar.setAlignment(Qt.AlignCenter)
                color = _RISK_BAR_COLORS[row[5]]
                bar.setStyleSheet(
                    "QProgressBar{border:0;color:#153454;background:#eef3fa} "
                    f"QProgressBar::chunk{{background:{color}}}"
                )
                forecast_table.setCellWidget(row_idx, 4, bar)

        stats = compute_trader_stats(rows)
        tabs.addTab(
            grid(
                ["Trader", "Settled", "Late", "Mean days", "Max days", "Revisions", "Outstanding"],
                stats,
            ),
            "History",
        )

        metrics = load_reference_metrics()
        panel = QWidget()
        eval_layout = QVBoxLayout(panel)
        eval_layout.addWidget(
            QLabel(
                "Original v0 only · synthetic evaluation  •  "
                f"Train / validation / test   {metrics['counts']}"
            )
        )
        eval_rows = [
            [
                name.title(),
                f"{data['late_accuracy']:.1%}",
                f"{data['delay_mae_days']} days",
                f"₹{data['first_payment_mae_inr']:,}",
                data["brier"],
            ]
            for name in ("lstm", "baseline")
            for data in (metrics[name],)
        ]
        eval_layout.addWidget(
            grid(
                ["Model", "Late accuracy", "Delay MAE", "First receipt MAE", "Brier score"],
                eval_rows,
            )
        )
        eval_layout.addWidget(
            QLabel(
                "Lower errors and Brier scores are better. "
                "The baseline uses six past invoices and assumes full payment."
            )
        )
        tabs.addTab(panel, "Model evaluation")

        note = QLabel(
            "Settlement means final payment date. First receipt is the estimated initial "
            "instalment, which may arrive earlier. Late risk estimates settlement after the "
            "due date. No default labels are available."
        )
        note.setWordWrap(True)
        box.addWidget(note)
