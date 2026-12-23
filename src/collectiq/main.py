"""Main PySide6 desktop window and application startup entry point."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any, Callable

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from collectiq.core import authentication, settings
from collectiq.core.config import (
    ALERT_INITIAL_DELAY_MS,
    ALERT_POLL_INTERVAL_MS,
    APP_TITLE,
    APP_VERSION,
)
from collectiq.database import connection, ledger
from collectiq.ui import inbox
from collectiq.ui.design import symbol, theme
from collectiq.ui.insights import Insights
from collectiq.ui.reports import Importer

STYLE = theme()


def label(text: str, kind: str = "") -> QLabel:
    """Create a QLabel with an optional Qt object name for stylesheet targeting."""
    widget = QLabel(text)
    widget.setObjectName(kind)
    return widget


class Window(QWidget):
    """Primary desktop window hosting authentication, navigation rail, and views."""

    def __init__(self, db: sqlite3.Connection) -> None:
        super().__init__()
        self.db = db
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_alerts)
        area = self.screen().availableGeometry()
        self.resize(min(1220, area.width() - 32), min(760, area.height() - 52))
        self.setWindowIcon(symbol("logo"))
        self.setWindowTitle(APP_TITLE)
        self.dark = settings.prefs(db).get("dark", False)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme(self.dark))
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(0, 0, 0, 0)
        self.box.setSpacing(16)
        self.role: str | None = None
        self.page_index: int | None = None
        self.had_imports = False
        self.signin()

    def page(self) -> QVBoxLayout:
        """Replace the active top-level view widget and return its layout."""
        if self.box.count():
            old = self.box.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        panel = QWidget()
        self.box.addWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setSpacing(16)
        return layout

    def signin(self, adding: bool = False) -> None:
        """Render the local sign-in, initial admin setup, or add-executive form."""
        self.timer.stop()
        if not adding:
            self.role = None
        root = self.page()
        frame = QFrame()
        frame.setObjectName("surface")
        frame.setFixedWidth(435)
        root.addWidget(frame, 0, Qt.AlignCenter)
        layout = QVBoxLayout(frame)
        layout.setSpacing(16)
        layout.setContentsMargins(36, 34, 36, 34)

        icon = QLabel()
        icon.setPixmap(symbol("logo").pixmap(40, 40))
        layout.addWidget(icon)
        layout.addWidget(label("CollectIQ    /    LOCAL WORKSPACE", "hint"))
        self.page_index = None

        first = not authentication.has_users(self.db)
        title = (
            "Create local administrator"
            if first
            else "Add collection executive"
            if adding
            else "Sign in"
        )
        layout.addStretch()
        layout.addWidget(label(title, "title"))
        self.user = QLineEdit()
        self.user.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("Password • minimum 10 characters")
        layout.addWidget(self.user)
        layout.addWidget(self.password)

        def submit() -> None:
            name, pw = self.user.text(), self.password.text()
            try:
                if first or adding:
                    authentication.register(self.db, name, pw, self.role)
                if not adding:
                    self.role = authentication.login(self.db, name, pw)
                self.password.clear()
                self.dashboard()
            except (ValueError, PermissionError, sqlite3.IntegrityError) as error:
                QMessageBox.warning(self, "Account", str(error))

        self.submit = QPushButton(title)
        self.submit.clicked.connect(submit)
        self.password.returnPressed.connect(submit)
        layout.addWidget(self.submit)
        if adding:
            cancel = QPushButton("Cancel")
            cancel.clicked.connect(self.dashboard)
            layout.addWidget(cancel)
        layout.addStretch()

    def dashboard(self) -> None:
        """Render the authenticated workspace with sidebar navigation and stacked pages."""
        from collectiq.ui.center import Center

        root = self.page()
        root.setContentsMargins(0, 0, 0, 0)
        line = QHBoxLayout()
        line.setSpacing(0)
        root.addLayout(line)

        rail = QFrame()
        rail.setObjectName("rail")
        rail.setFixedWidth(201)
        nav = QVBoxLayout(rail)
        nav.setContentsMargins(13, 20, 13, 15)
        nav.setSpacing(4)
        brand = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(symbol("logo").pixmap(30, 30))
        brand.addWidget(icon)
        brand.addWidget(label("CollectIQ", "brand"), 1)
        nav.addLayout(brand)

        rail_scroll = QScrollArea()
        rail_scroll.setWidgetResizable(True)
        rail_scroll.setFixedWidth(203)
        rail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        rail_scroll.setWidget(rail)
        line.addWidget(rail_scroll)

        workspace = QScrollArea()
        workspace.setWidgetResizable(True)
        pane = QWidget()
        pane.setMinimumSize(786, 620)
        workspace.setWidget(pane)
        line.addWidget(workspace, 1)

        body = QVBoxLayout(pane)
        body.setContentsMargins(22, 17, 22, 14)
        body.setSpacing(12)
        top = QHBoxLayout()
        self.heading = label("Overview", "title")
        top.addWidget(self.heading)
        top.addStretch()
        self.meta = label("", "hint")
        top.addWidget(self.meta)
        body.addLayout(top)

        self.pages = stack = QStackedWidget()
        body.addWidget(stack, 1)
        self.links: list[QPushButton] = []

        def add_link(text: str, icon_name: str, callback: Callable[[], Any]) -> QPushButton:
            btn = QPushButton(symbol(icon_name), "  " + text)
            btn.setIconSize(QSize(18, 18))
            btn.setObjectName("nav")
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(callback)
            nav.addWidget(btn)
            return btn

        titles = [
            "Overview",
            "Payment forecasts",
            "Trader history",
            "Model evaluation",
            "Demo queue",
        ]

        def show(index: int) -> None:
            self.page_index = index
            stack.setCurrentIndex(index)
            for idx, btn in enumerate(self.links):
                btn.setChecked(idx == index)
            self.heading.setText(titles[index])
            self.meta.setText(
                self.import_summary
                if index < 4
                else "Fixed demo data   /   Separate from imports"
            )

        def open_dialog(dialog_cls: type[QDialog]) -> None:
            dlg = dialog_cls(self)
            dlg.exec()
            dlg.deleteLater()
            if self.role:
                self.dashboard()

        nav.addWidget(label("ANALYSIS", "section"))
        nav_icons = ["overview", "forecast", "history", "model", "queue"]
        for i, (title, icon_key) in enumerate(zip(titles, nav_icons)):
            btn = add_link(title, icon_key, lambda _checked=False, n=i: show(n))
            btn.setCheckable(True)
            self.links.append(btn)

        nav.addWidget(label("TOOLS", "section"))
        add_link("Import PDF", "import", lambda: open_dialog(Importer))
        add_link("Smart alerts", "alerts", lambda: self.check_alerts(True))
        reports_label = "Reports && settings" if self.role == "Admin" else "Reports"
        add_link(reports_label, "report", lambda: open_dialog(Center))
        if self.role == "Admin":
            add_link("Add executive", "add", lambda: self.signin(True))
        nav.addStretch()
        nav.addWidget(label(f"{self.role}   /   Local   ·   {APP_VERSION}", "user"))

        def toggle_theme() -> None:
            self.dark = not self.dark
            settings.save(self.db, dark=self.dark)
            app = QApplication.instance()
            if app is not None:
                app.setStyleSheet(theme(self.dark))
            toggle_btn.setText("  Light mode" if self.dark else "  Dark mode")

        toggle_btn = add_link("Light mode" if self.dark else "Dark mode", "theme", toggle_theme)
        add_link("Sign out", "out", lambda: self.signin(False))

        analysis = Insights(self)
        tabs = analysis.findChild(QTabWidget)
        count = ledger.count_report_rows(self.db)
        version = settings.prefs(self.db)["active"]
        self.import_summary = (
            f"{count:,} imported    /    {len(analysis.results)} open    /    "
            f"Synthetic base · v{version}"
        )
        for n in range(4):
            child = tabs.widget(0)
            tabs.removeTab(0)
            if n in (1, 2):
                holder = QWidget()
                holder_layout = QVBoxLayout(holder)
                holder_layout.setContentsMargins(0, 0, 0, 0)
                query = QLineEdit()
                placeholder = (
                    "Filter by invoice or risk band" if n == 1 else "Filter by trader ID"
                )
                query.setPlaceholderText(placeholder)
                holder_layout.addWidget(query)
                holder_layout.addWidget(child, 1)

                def filter_rows(
                    text: str,
                    tbl: Any = child,
                    cols: tuple[int, ...] = (0, 5) if n == 1 else (0,),
                ) -> None:
                    needle = text.strip().lower()
                    for row_idx in range(tbl.rowCount()):
                        matched = any(needle in tbl.item(row_idx, col).text().lower() for col in cols)
                        tbl.setRowHidden(row_idx, not matched)

                query.textChanged.connect(filter_rows)
                hint_text = (
                    "Uses six earlier settlements. Risk means late settlement, not default. "
                    "First receipt may precede settlement."
                    if n == 1
                    else "Historical delays use the effective due date. "
                    "Outstanding balances reflect saved imports."
                )
                desc = label(hint_text, "hint")
                desc.setWordWrap(True)
                holder_layout.addWidget(desc)
                child = holder
            if n < 3 and not count:
                child.deleteLater()
                child = QWidget()
                empty_layout = QVBoxLayout(child)
                empty_layout.addStretch()
                empty_layout.addWidget(label("Import your first report", "title"))
                empty_layout.addWidget(
                    label(
                        "Select samples/6-month.pdf, review the invoices and save them to enable forecasts."
                    )
                )
                open_pdf = QPushButton("Import PDF")
                open_pdf.clicked.connect(lambda: open_dialog(Importer))
                empty_layout.addWidget(open_pdf)
                empty_layout.addStretch()
            stack.addWidget(child)
        analysis.deleteLater()

        demo = QWidget()
        stack.addWidget(demo)
        layout = QVBoxLayout(demo)
        layout.setContentsMargins(0, 0, 0, 0)
        rows = list(ledger.queue(self.db, date.today()))
        cards = QHBoxLayout()
        layout.addLayout(cards)
        card_texts = [
            f"Outstanding   ₹{sum(r[3] for r in rows):,}",
            f"Open invoices   {len(rows)}",
            f"Due in 2 days   {sum(r[4] == 2 for r in rows)}",
        ]
        for text in card_texts:
            cards.addWidget(label(text, "card"))

        self.table = table = QTableWidget(len(rows), 6)
        table.setHorizontalHeaderLabels(["Trader", "Invoice", "Due date", "Balance", "Days left", "Action"])
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(35)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setShowGrid(False)
        for row_idx, (name, key, due, amount, days_left, action, _original) in enumerate(rows):
            for col_idx, value in enumerate([name, key, due, f"₹{amount:,}", str(days_left), action]):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter)
                if col_idx == 5:
                    item.setForeground(QColor("#cf7525" if days_left == 2 else "#219c96"))
                table.setItem(row_idx, col_idx, item)
        layout.addWidget(table)

        def preview_reminder(row_idx: int, _col_idx: int) -> None:
            name, key, due, amount, days_left, action, original = rows[row_idx]
            detail = "Revised due date" if due != original else "Due date"
            message = f"{name} • {key}\nOutstanding ₹{amount:,}\n{detail} {due}\n"
            if days_left == 2:
                message += (
                    f"\nReminder preview\nHello {name}, please arrange payment of "
                    f"₹{amount:,} for invoice {key} by the {detail.lower()} of {due}."
                )
            else:
                message += "\nNo call due today."
            QMessageBox.information(self, action, message)

        table.cellDoubleClicked.connect(preview_reminder)
        layout.addWidget(
            label("Double-click an invoice to preview its reminder. No calls are placed.")
        )
        history_btn = QPushButton("View selected trader’s payment history")
        history_btn.clicked.connect(lambda: self.history(rows[max(table.currentRow(), 0)][0]))
        history_btn.setEnabled(bool(rows))
        table.selectRow(0)
        layout.addWidget(history_btn)

        index = self.page_index
        if index is None or (index == 4 and not self.had_imports and count):
            index = 0 if count else 4
        self.had_imports = bool(count)
        show(index)
        self.timer.start(ALERT_POLL_INTERVAL_MS)
        QTimer.singleShot(ALERT_INITIAL_DELAY_MS, self.check_alerts)

    def check_alerts(self, manual: bool = False) -> None:
        """Poll smart alerts if the main window is visible and no modal dialog is open."""
        can_run = (
            self.isVisible()
            and self.role
            and self.timer.isActive()
            and not QApplication.activeModalWidget()
        )
        if can_run:
            try:
                inbox.run(self, manual)
            except sqlite3.Error as exc:
                if manual:
                    QMessageBox.warning(self, "Reminder database", str(exc))

    def history(self, name: str) -> None:
        """Show historical payments for the selected demo trader."""
        dialog = QDialog(self)
        dialog.resize(760, 520)
        dialog.setWindowTitle(f"{name} • Payment history")
        data = ledger.get_trader_payment_history(self.db, name)
        table = QTableWidget(len(data), 5)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setHorizontalHeaderLabels(["Invoice", "Issued", "Due", "Paid on", "Paid (INR)"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for row_idx, row in enumerate(data):
            for col_idx, value in enumerate(row):
                table.setItem(row_idx, col_idx, QTableWidgetItem(str(value)))
        QVBoxLayout(dialog).addWidget(table)
        dialog.exec()


def run() -> None:
    """Launch the CollectIQ desktop application using the persistent local database."""
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    db = connection.open_default_database()
    ledger.seed(db, date.today())
    window = Window(db)
    window.show()
    app.exec()
    db.close()


if __name__ == "__main__":
    run()
