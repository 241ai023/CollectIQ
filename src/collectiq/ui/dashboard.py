"""Interactive Overview dashboard with KPI cards, bar charts, and priority table."""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Sequence

from PySide6.QtCore import QDate, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidgetItem,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from collectiq.ai.forecast import compute_portfolio
from collectiq.utils.formatters import money

portfolio = compute_portfolio

_BAND_COLORS = {
    "High": "#ffd8dc",
    "Medium": "#ffe6ae",
    "Low": "#c0eee5",
}


class Plot(QFrame):
    """Horizontal bar chart supporting hover tooltips and click-to-filter selection."""

    picked = Signal(int)

    def __init__(self, title: str, names: list[str], colors: list[str]) -> None:
        super().__init__()
        self.setObjectName("chart")
        self.setMinimumSize(310, 169)
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.names = names
        self.title = title
        self.colors = colors
        self.values: list[int] = [0] * len(names)
        self.selected = -1
        self.hover = -1

    def index(self, event: Any) -> int:
        """Map a pointer event position to the hovered/clicked bar index."""
        y = event.position().y()
        return int((y - 36) // self.step()) if 36 <= y < self.height() - 8 else -1

    def step(self) -> float:
        """Return vertical spacing in pixels between bar rows."""
        return (self.height() - 44) / len(self.names)

    def mouseMoveEvent(self, event: Any) -> None:
        self.hover = idx = self.index(event)
        if 0 <= idx < len(self.names):
            total = sum(self.values)
            share = self.values[idx] / total if total else 0
            QToolTip.showText(
                event.globalPosition().toPoint(),
                f"{self.names[idx]}   •   {money(self.values[idx])}   •   "
                f"{share:.1%} of chart total",
                self,
            )
        self.update()

    def leaveEvent(self, event: Any) -> None:
        self.hover = -1
        self.update()

    def mousePressEvent(self, event: Any) -> None:
        idx = self.index(event)
        if 0 <= idx < len(self.names):
            self.picked.emit(idx)

    def paintEvent(self, event: Any) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        ink = self.palette().windowText().color()
        font = self.font()
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(ink)
        painter.drawText(16, 24, self.title)
        maximum = max(1, max(self.values))

        for i, (name, val) in enumerate(zip(self.names, self.values)):
            y = 36 + self.step() * (i + 0.5)
            color = QColor(self.colors[i])
            painter.setPen(Qt.NoPen)
            if i in (self.selected, self.hover):
                shade = QColor(color)
                shade.setAlpha(48 if i == self.selected else 23)
                painter.setBrush(shade)
                painter.drawRoundedRect(
                    QRectF(7, y - self.step() / 2, self.width() - 14, self.step()),
                    5,
                    5,
                )
            bar_width = self.width() - 198
            track = QColor(ink)
            track.setAlpha(22)
            painter.setBrush(track)
            painter.drawRoundedRect(QRectF(90, y - 4, bar_width, 8), 4, 4)
            painter.setBrush(color)
            if val:
                painter.drawRoundedRect(
                    QRectF(90, y - 4, max(2, bar_width * val / maximum), 8),
                    4,
                    4,
                )
            painter.setPen(ink)
            font.setBold(i == self.selected)
            font.setPixelSize(12)
            painter.setFont(font)
            painter.drawText(QRectF(16, y - 10, 74, 20), Qt.AlignVCenter, name)
            painter.drawText(
                QRectF(self.width() - 106, y - 10, 90, 20),
                Qt.AlignRight | Qt.AlignVCenter,
                money(val),
            )
        painter.end()


class Overview(QWidget):
    """Summary dashboard showing KPIs, overdue ageing, settlement projections, and priority."""

    def __init__(
        self,
        rows: Sequence[tuple],
        results: Sequence[Sequence[Any]],
        grid_factory: Callable[..., Any],
    ) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(11)

        filters = QHBoxLayout()
        layout.addLayout(filters)
        self.search = search = QLineEdit()
        search.setPlaceholderText("Find a trader or invoice")
        self.band = band = QComboBox()
        band.addItems(["All bands", "High", "Medium", "Low", "Unrated"])
        self.anchor = anchor = QDateEdit(QDate.currentDate())
        anchor.setCalendarPopup(True)
        anchor.setDisplayFormat("dd MMM yyyy")
        clear = QPushButton("Reset filters")
        clear.setObjectName("secondary")
        for widget in (QLabel("Start date"), anchor, search, band, clear):
            filters.addWidget(widget)

        cards = QHBoxLayout()
        layout.addLayout(cards)
        kpi_labels: list[QLabel] = []
        kpi_defs = [
            ("Outstanding", "#219c96"),
            ("Past due", "#ee9162"),
            ("High risk", "#df627c"),
            ("30-day settlements", "#7292de"),
        ]
        for name, color in kpi_defs:
            frame = QFrame()
            frame.setObjectName("surface")
            block = QVBoxLayout(frame)
            block.setContentsMargins(14, 10, 12, 11)
            block.setSpacing(4)
            block.addWidget(QLabel(f'<span style="color:{color}">●</span> &nbsp;{name}'))
            val_label = QLabel()
            val_label.setStyleSheet("font-size:21px;font-weight:bold")
            block.addWidget(val_label)
            cards.addWidget(frame, 1)
            kpi_labels.append(val_label)

        charts = QHBoxLayout()
        layout.addLayout(charts)
        self.plots = [
            Plot(
                "Balance by days overdue",
                ["Future", "0–30", "31–60", "61–90", "91+"],
                ["#19aa99", "#528fd8", "#eca342", "#ee8156", "#dc5064"],
            ),
            Plot(
                "Projected settlements  ·  days from start",
                ["0–6", "7–13", "14–20", "21–29"],
                ["#5589dd"] * 4,
            ),
        ]
        for plot in self.plots:
            charts.addWidget(plot)

        self.summary = QLabel()
        layout.addWidget(self.summary)
        self.table = table = grid_factory(
            ["Trader", "Invoice", "Balance", "Due", "Settlement", "Risk", "Band", "Priority"],
            [],
        )
        table.setMinimumHeight(122)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setShowGrid(False)
        table.horizontalHeader().setMinimumSectionSize(90)
        table.verticalHeader().setDefaultSectionSize(35)
        layout.addWidget(table, 1)

        note = QLabel(
            "Current balances grouped by estimated final payment date. "
            "Earlier instalments, past estimates and unrated invoices are excluded from projections."
        )
        note.setWordWrap(True)
        note.setObjectName("hint")
        layout.addWidget(note)

        def refresh(*_args: Any) -> None:
            start = anchor.date().toPython()
            queue, cash, age = compute_portfolio(rows, results, start)
            overdue = sum(row[5] - row[6] for row in rows if row[4] < str(start))
            kpi_values = [
                money(sum(age)),
                money(overdue),
                str(sum(row[6] == "High" for row in queue)),
                money(sum(cash)),
            ]
            for label, value in zip(kpi_labels, kpi_values):
                label.setText(value)
            for plot, amounts in zip(self.plots, (age, cash)):
                plot.values = amounts
                plot.update()

            table.setRowCount(0)
            query_text = search.text().strip().lower()
            age_pick, cash_pick = (plot.selected for plot in self.plots)
            for row in queue:
                if band.currentIndex() and band.currentText() != row[6]:
                    continue
                if query_text not in f"trader {row[0]} {row[1]}".lower():
                    continue
                if age_pick >= 0:
                    bucket = sum((start - date.fromisoformat(row[3])).days >= n for n in (0, 31, 61, 91))
                    if age_pick != bucket:
                        continue
                if cash_pick >= 0:
                    if row[-1] is None:
                        continue
                    offset = (date.fromisoformat(row[4]) - start).days
                    if not 0 <= offset < 30 or min(offset // 7, 3) != cash_pick:
                        continue

                row_idx = table.rowCount()
                table.insertRow(row_idx)
                display = [*row[:-1], money(row[-1]) if row[-1] is not None else "—"]
                for col_idx, value in enumerate(display):
                    item = QTableWidgetItem(value)
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setToolTip("Balance × displayed late risk" if col_idx == 7 else value)
                    if col_idx == 6:
                        color = _BAND_COLORS.get(value, "#dedede")
                        tag = QLabel(value)
                        tag.setAlignment(Qt.AlignCenter)
                        tag.setAttribute(Qt.WA_TransparentForMouseEvents)
                        tag.setStyleSheet(
                            "QLabel{background:"
                            + color
                            + ";color:#142b44;margin:5px 10px;border-radius:7px;"
                            "font-weight:bold;font-size:12px}"
                        )
                        table.setCellWidget(row_idx, col_idx, tag)
                        item.setText("")
                    table.setItem(row_idx, col_idx, item)

            count = table.rowCount()
            hint = (
                "Click a chart row to filter"
                if count
                else "No matches · reset filters or review imports"
            )
            self.summary.setText(
                f"<b>Collection priority &nbsp; {count} of {len(queue)}</b> &nbsp; · &nbsp; {hint}"
            )

        def select(which: Plot | None, index: int) -> None:
            for plot in self.plots:
                plot.selected = index if plot is which and plot.selected != index else -1
            refresh()

        def reset() -> None:
            search.clear()
            band.setCurrentIndex(0)
            select(None, -1)

        for plot in self.plots:
            plot.picked.connect(lambda idx, p=plot: select(p, idx))
        clear.clicked.connect(reset)
        search.textChanged.connect(refresh)
        band.currentIndexChanged.connect(refresh)
        anchor.dateChanged.connect(refresh)
        refresh()
