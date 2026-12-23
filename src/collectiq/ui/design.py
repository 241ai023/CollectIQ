"""Light/dark QSS themes and programmatically drawn vector navigation icons."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap


def theme(dark: bool = False) -> str:
    """Return the Qt stylesheet string for either the dark or light palette."""
    bg, card, ink, muted, edge, hover, rangebg = (
        ("#0d1928", "#172639", "#f0f6ff", "#adc2d6", "#31445b", "#204c55", "#253b52")
        if dark
        else ("#f3f6fa", "#ffffff", "#142b44", "#50677f", "#dce5ed", "#d8f5ee", "#eaf0f6")
    )
    stylesheet = """
    QWidget{font:13px 'Segoe UI';color:INK;background:BG}
    QLabel,QRadioButton,QCheckBox{background:transparent}
    QLabel#title{font-size:25px;font-weight:bold}
    QLabel#brand{font-size:24px;font-weight:bold;color:#f5fcff}
    QLabel#hint{color:MUTED;font-size:12px}
    QLabel#section{color:#8da8bf;font:bold 11px 'Segoe UI';padding:9px 6px 2px}
    QFrame#rail{background:#10253d}
    QFrame#rail QLabel#user{color:#b0d0e5;padding:5px}
    QLabel#card,QFrame#surface,QWidget#chart{background:CARD;border:1px solid EDGE;border-radius:11px}
    QLabel#card{padding:12px;font-size:15px;font-weight:bold}
    QPushButton{background:#00796e;color:white;padding:9px 13px;border-radius:7px;font-weight:bold}
    QPushButton:hover{background:#00655b}
    QPushButton:disabled{background:#64788b;color:#dde5ef}
    QPushButton:focus{border:1px solid #39bfa9}
    QPushButton#nav{background:transparent;color:#d7e6f4;text-align:left;padding:10px 9px;font-weight:normal}
    QPushButton#nav:hover{background:#203b55}
    QPushButton#nav:checked{background:#165954;color:white;font-weight:bold}
    QPushButton#secondary{background:CARD;color:INK;border:1px solid EDGE}
    QPushButton#secondary:hover{background:HOVER}
    QLineEdit,QComboBox,QDateEdit,QSpinBox,QTextBrowser{background:CARD;border:1px solid EDGE;padding:7px;border-radius:6px}
    QLineEdit:focus,QComboBox:focus,QDateEdit:focus{border-color:#00998a}
    QComboBox QAbstractItemView{background:CARD;selection-background-color:HOVER;selection-color:INK}
    QTableWidget{background:CARD;alternate-background-color:BG;border:1px solid EDGE;border-radius:8px;gridline-color:EDGE;selection-background-color:HOVER;selection-color:INK}
    QTableWidget::item{border-bottom:1px solid EDGE;padding:2px}
    QTableWidget::item:hover{background:HOVER}
    QHeaderView::section{background:RANGE;color:MUTED;font:bold 12px 'Segoe UI';padding:9px 2px;border:0}
    QTabBar::tab{background:transparent;color:MUTED;padding:9px 14px;border-bottom:2px solid transparent}
    QTabBar::tab:selected{color:INK;font-weight:bold;border-bottom:2px solid #12ad99}
    QTabWidget::pane,QScrollArea{border:0}
    QToolTip{background:#10253d;color:white;padding:5px;border:0}
    QScrollBar:vertical{background:transparent;width:11px}
    QScrollBar::handle:vertical{background:#859aaf;min-height:32px;border-radius:5px}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0}
    """
    return (
        stylesheet.replace("INK", ink)
        .replace("MUTED", muted)
        .replace("EDGE", edge)
        .replace("CARD", card)
        .replace("HOVER", hover)
        .replace("RANGE", rangebg)
        .replace("BG", bg)
    )


def symbol(name: str) -> QIcon:
    """Render a crisp 48x48 vector icon matching the sidebar palette."""
    pix = QPixmap(48, 48)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(2, 2)
    painter.setPen(QPen(QColor("#b8e2e3"), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    if name == "logo":
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#27c8b1"))
        painter.drawRoundedRect(0, 0, 24, 24, 6, 6)
        painter.setBrush(QColor("#10253d"))
        for x, y in [(5, 13), (10, 9), (15, 5)]:
            painter.drawRoundedRect(x, y, 3, 19 - y, 1, 1)
    elif name == "overview":
        for x in (3, 13):
            for y in (3, 13):
                painter.drawRoundedRect(x, y, 7, 7, 1, 1)
    elif name == "forecast":
        painter.drawPolyline([QPointF(x, y) for x, y in [(3, 18), (9, 11), (13, 14), (21, 5)]])
        painter.drawLine(15, 5, 21, 5)
        painter.drawLine(21, 5, 21, 11)
    elif name == "history":
        painter.drawEllipse(3, 3, 18, 18)
        painter.drawLine(12, 7, 12, 12)
        painter.drawLine(12, 12, 16, 14)
    elif name == "import":
        painter.drawLine(12, 3, 12, 16)
        painter.drawLine(7, 11, 12, 16)
        painter.drawLine(17, 11, 12, 16)
        painter.drawLine(4, 20, 20, 20)
    elif name == "alerts":
        painter.drawEllipse(3, 3, 18, 18)
        painter.drawLine(12, 7, 12, 13)
        painter.drawPoint(12, 17)
    elif name == "model":
        for x, y in [(5, 13), (12, 6), (19, 9)]:
            painter.drawLine(x, y, x, 20)
    elif name == "theme":
        painter.drawEllipse(4, 4, 16, 16)
        painter.setBrush(QColor("#b8e2e3"))
        painter.drawPie(4, 4, 16, 16, 90 * 16, 180 * 16)
    elif name == "out":
        painter.drawLine(5, 4, 5, 20)
        painter.drawLine(9, 12, 21, 12)
        painter.drawLine(16, 7, 21, 12)
        painter.drawLine(16, 17, 21, 12)
    elif name == "add":
        painter.drawLine(4, 12, 20, 12)
        painter.drawLine(12, 4, 12, 20)
    else:
        painter.drawRoundedRect(4, 3, 16, 18, 2, 2)
        for y in (8, 12, 16):
            painter.drawLine(8, y, 16, y)

    painter.end()
    return QIcon(pix)
