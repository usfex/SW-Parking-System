"""Colours, fonts and the application style sheet.

The look comes from the car park itself: asphalt, white bay paint, the blue parking sign and
the red and green space LEDs. Bahnschrift is the Windows version of the DIN road-sign typeface.
"""

from pathlib import Path

from PySide6.QtGui import QColor, QFont, QIcon, QPalette
from PySide6.QtWidgets import QApplication

ASSETS = Path(__file__).parent / "assets"

ASPHALT = "#23282d"
ASPHALT_LIGHT = "#343b42"
PAINT = "#f4f5f1"
BACKGROUND = "#eceeeb"
SURFACE = "#ffffff"
INK = "#1c2126"
MUTED = "#59636b"
LINE = "#d3d8d4"
SIGN_BLUE = "#0b57a4"
SIGN_BLUE_DARK = "#08437f"
LED_GREEN = "#35c46f"
LED_RED = "#f0483e"
GOOD = "#14713a"
BAD = "#b3261e"
WAITING = "#8a5a00"

STYLE_SHEET = f"""
* {{ color: {INK}; }}
QMainWindow, #page {{ background: {BACKGROUND}; }}
QToolTip {{ background: {INK}; color: {PAINT}; border: none; padding: 4px; }}

#title {{ font-size: 26px; font-weight: 600; }}
#subtitle {{ color: {MUTED}; }}
#heading {{ font-size: 16px; font-weight: 600; }}
#fieldLabel {{ color: {MUTED}; font-size: 12px; }}
#hint {{ color: {MUTED}; font-size: 12px; }}

#card {{ background: {SURFACE}; border: 1px solid {LINE}; border-radius: 8px; }}

#banner {{ border-radius: 6px; padding: 10px 14px; font-weight: 600; }}
#banner[kind="good"] {{ background: #dff3e6; color: {GOOD}; }}
#banner[kind="bad"] {{ background: #fbe3e1; color: {BAD}; }}

QLineEdit, QComboBox, QDateEdit, QSpinBox {{
    background: {SURFACE}; border: 1px solid #a9b1ac; border-radius: 5px;
    padding: 0 10px;
    selection-background-color: {SIGN_BLUE}; selection-color: white;
}}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus {{
    border: 2px solid {SIGN_BLUE}; padding: 0 9px;
}}

QComboBox::drop-down, QDateEdit::drop-down {{ border: none; width: 28px; }}
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{(ASSETS / "arrow.png").as_posix()}"); width: 12px; height: 12px;
}}

QPushButton {{
    background: {SURFACE}; border: 1px solid #a9b1ac; border-radius: 5px;
    padding: 0 16px; min-height: 34px; font-weight: 600;
}}
QPushButton:hover {{ background: #f0f3f0; }}
QPushButton:focus {{ border: 2px solid {SIGN_BLUE}; padding: 0 15px; }}
QPushButton:disabled {{ color: #9aa29d; background: #f3f4f2; border-color: {LINE}; }}
QPushButton[kind="primary"] {{ background: {SIGN_BLUE}; color: white; border-color: {SIGN_BLUE}; }}
QPushButton[kind="primary"]:hover {{ background: {SIGN_BLUE_DARK}; }}
QPushButton[kind="primary"]:focus {{ border: 2px solid {INK}; }}
QPushButton[kind="primary"]:disabled {{
    background: #b9c6d3; border-color: #b9c6d3; color: white;
}}
QPushButton[kind="danger"] {{ color: {BAD}; border-color: {BAD}; }}
QPushButton[kind="link"] {{
    background: transparent; border: none; color: {SIGN_BLUE}; padding: 0 4px; min-height: 26px;
}}
QPushButton[kind="link"]:hover, QPushButton[kind="link"]:focus {{ text-decoration: underline; }}

QTableWidget {{
    background: {SURFACE}; border: none; gridline-color: transparent;
    selection-background-color: #dbe8f5; selection-color: {INK}; outline: none;
}}
QTableWidget::item {{ padding: 0 8px; border-bottom: 1px solid #e8ebe8; }}
QHeaderView::section {{
    background: {SURFACE}; color: {MUTED}; border: none; border-bottom: 2px solid {LINE};
    padding: 7px 8px; font-weight: 600;
}}

QTabWidget::pane {{ border: none; }}
QTabBar::tab {{
    background: transparent; color: {MUTED}; padding: 9px 16px; font-weight: 600;
    border-bottom: 3px solid transparent;
}}
QTabBar::tab:selected {{ color: {INK}; border-bottom-color: {SIGN_BLUE}; }}
QTabBar::tab:focus {{ color: {SIGN_BLUE}; }}

QScrollArea {{ border: none; background: transparent; }}
#scrollBody {{ background: transparent; }}

#sidebar, #board {{ background: {ASPHALT}; }}
#sidebar QLabel, #board QLabel {{ color: {PAINT}; background: transparent; }}
#sidebar #quiet, #board #quiet {{ color: #b4bcc2; }}
#sidebar QPushButton {{
    background: transparent; color: #d5dade; border: none; border-left: 4px solid transparent;
    border-radius: 0; text-align: left; padding: 0 18px; min-height: 42px; font-weight: 400;
}}
#sidebar QPushButton:hover {{ background: {ASPHALT_LIGHT}; }}
#sidebar QPushButton:focus {{ background: {ASPHALT_LIGHT}; color: white; }}
#sidebar QPushButton:checked {{
    background: {ASPHALT_LIGHT}; color: white; border-left-color: {PAINT}; font-weight: 600;
}}
"""


def heading_font(size: int, weight: QFont.Weight = QFont.Weight.DemiBold) -> QFont:
    font = QFont(["Bahnschrift", "DIN Alternate", "Segoe UI"])
    font.setPixelSize(size)
    font.setWeight(weight)
    return font


def app_icon() -> QIcon:
    return QIcon(str(ASSETS / "app.ico"))


def apply_theme(qt_app: QApplication) -> None:
    """Use one light theme on every machine, whatever the Windows colour mode is."""
    qt_app.setStyle("Fusion")
    palette = QPalette()
    for role, colour in (
        (QPalette.ColorRole.Window, BACKGROUND),
        (QPalette.ColorRole.Base, SURFACE),
        (QPalette.ColorRole.AlternateBase, BACKGROUND),
        (QPalette.ColorRole.Button, SURFACE),
        (QPalette.ColorRole.Text, INK),
        (QPalette.ColorRole.WindowText, INK),
        (QPalette.ColorRole.ButtonText, INK),
        (QPalette.ColorRole.PlaceholderText, "#7c868d"),
        (QPalette.ColorRole.Highlight, SIGN_BLUE),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
    ):
        palette.setColor(role, QColor(colour))
    qt_app.setPalette(palette)
    font = QFont("Segoe UI")
    font.setPixelSize(14)
    qt_app.setFont(font)
    qt_app.setStyleSheet(STYLE_SHEET)
    qt_app.setWindowIcon(app_icon())
