"""Draw the parking-sign icon and the drop-down arrow. Run: python packaging/make_icon.py"""

import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen

ASSETS = Path(__file__).parent.parent / "campus_parking" / "views" / "assets"
WEB_ICON = Path(__file__).parent.parent / "campus_parking" / "web" / "static" / "icon.png"
SIZE = 256


def blank(size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    return image


def draw_icon() -> QImage:
    image = blank(SIZE)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("white"))
    painter.drawRoundedRect(QRectF(4, 4, 248, 248), 44, 44)
    painter.setBrush(QColor("#0b57a4"))
    painter.drawRoundedRect(QRectF(16, 16, 224, 224), 34, 34)
    font = QFont("Bahnschrift")
    font.setPixelSize(200)
    font.setWeight(QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(QColor("white"))
    painter.drawText(QRectF(0, 6, SIZE, SIZE), Qt.AlignmentFlag.AlignCenter, "P")
    painter.end()
    return image


def draw_arrow() -> QImage:
    image = blank(24)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor("#59636b"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawPolyline([QPointF(4, 8), QPointF(12, 16), QPointF(20, 8)])
    painter.end()
    return image


def main() -> None:
    application = QGuiApplication(sys.argv)
    for name, image in (("app.ico", draw_icon()), ("arrow.png", draw_arrow())):
        if not image.save(str(ASSETS / name)):
            raise SystemExit(f"Could not write {ASSETS / name}")
    web_icon = draw_icon().scaled(128, 128, mode=Qt.TransformationMode.SmoothTransformation)
    if not web_icon.save(str(WEB_ICON)):
        raise SystemExit(f"Could not write {WEB_ICON}")
    application.quit()


if __name__ == "__main__":
    main()
