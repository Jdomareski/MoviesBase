from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

DARK_QSS = """
QWidget {
    font-family: "Segoe UI";
    font-size: 9.5pt;
    color: #E6E8EB;
    background-color: #181A1F;
}
QMenuBar {
    background-color: #14161A;
    border-bottom: 1px solid #2A2E37;
    padding: 2px;
}
QMenuBar::item:selected {
    background-color: #2A3240;
}
QMenu {
    background-color: #1E2128;
    border: 1px solid #323742;
}
QMenu::item:selected {
    background-color: #2D5A88;
}
QMenu::item:disabled {
    color: #6B7280;
}
QSplitter::handle {
    background-color: #2A2E37;
    width: 3px;
}
QHeaderView::section {
    background-color: #20242C;
    color: #D1D5DB;
    padding: 5px 8px;
    border: 0px;
    border-right: 1px solid #2E333D;
    border-bottom: 1px solid #2E333D;
}
QTreeWidget, QTableWidget, QTextBrowser, QLineEdit {
    background-color: #1B1E24;
    border: 1px solid #2C313B;
    selection-background-color: #2B547E;
}
QPushButton {
    background-color: #252A34;
    border: 1px solid #3A414F;
    border-radius: 4px;
    padding: 5px 12px;
}
QPushButton:hover {
    background-color: #303744;
}
QPushButton:disabled {
    color: #6B7280;
    background-color: #1C1F26;
}
"""

LIGHT_QSS = """
QWidget {
    font-family: "Segoe UI";
    font-size: 9.5pt;
    color: #1F2328;
    background-color: #F6F8FA;
}
QMenuBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #D0D7DE;
}
QMenu {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
}
QMenu::item:disabled {
    color: #8C959F;
}
QTreeWidget, QTableWidget, QTextBrowser, QLineEdit {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
}
"""


def apply_skin(app: QApplication, skin: str) -> None:
    font = QFont("Segoe UI")
    font.setPointSize(10)
    app.setFont(font)

    normalized = (skin or "dark").lower()
    if normalized == "light":
        app.setStyleSheet(LIGHT_QSS)
    elif normalized == "system":
        app.setStyleSheet("QWidget { font-family: 'Segoe UI'; }")
    else:
        app.setStyleSheet(DARK_QSS)