"""Reusable widgets."""

from collections.abc import Callable, Iterable, Sequence

from PySide6.QtCore import QDate, QEvent, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import LEDStatus, ParkingArea, PermitStatus, ViolationStatus
from . import theme

_STATUS_COLOURS = {
    PermitStatus.PENDING: theme.WAITING,
    PermitStatus.ACTIVE: theme.GOOD,
    PermitStatus.REJECTED: theme.BAD,
    PermitStatus.EXPIRED: theme.MUTED,
    PermitStatus.REVOKED: theme.BAD,
    ViolationStatus.REPORTED: theme.WAITING,
    ViolationStatus.CONFIRMED: theme.BAD,
    ViolationStatus.PAID: theme.GOOD,
    ViolationStatus.DISMISSED: theme.MUTED,
}
Status = PermitStatus | ViolationStatus
INPUT_HEIGHT = 36


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    widget = QLabel(text)
    widget.setObjectName(name)
    widget.setWordWrap(wrap)
    if name in ("title", "heading"):
        widget.setFont(theme.heading_font(16))
    return widget


def button(text: str, on_click: Callable[[], object], kind: str = "") -> QPushButton:
    widget = QPushButton(text)
    widget.setProperty("kind", kind)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(lambda: on_click())
    return widget


def line_edit(placeholder: str = "", password: bool = False, max_length: int = 200) -> QLineEdit:
    widget = QLineEdit()
    widget.setPlaceholderText(placeholder)
    widget.setMaxLength(max_length)
    if password:
        widget.setEchoMode(QLineEdit.EchoMode.Password)
    return widget


def date_edit() -> QDateEdit:
    widget = QDateEdit(QDate.currentDate())
    widget.setCalendarPopup(True)
    widget.setDisplayFormat("yyyy-MM-dd")
    return widget


def field(caption: str, editor: QWidget) -> QWidget:
    """An input with a visible label above it."""
    holder = QWidget()
    layout = QVBoxLayout(holder)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    text = label(caption, "fieldLabel")
    text.setBuddy(editor)
    editor.setAccessibleName(caption)
    editor.setFixedHeight(INPUT_HEIGHT)
    layout.addWidget(text)
    layout.addWidget(editor)
    return holder


class Card(QFrame):
    """A white panel with an optional heading."""

    def __init__(self, heading: str = "", hint: str = ""):
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(10)
        if heading:
            self.body.addWidget(label(heading, "heading"))
        if hint:
            self.body.addWidget(label(hint, "hint", wrap=True))

    def add_row(self, *widgets: QWidget) -> None:
        """Place inputs and buttons side by side, lined up along the bottom."""
        row = QHBoxLayout()
        row.setSpacing(10)
        for widget in widgets:
            stretch = 0 if isinstance(widget, QPushButton) else 1
            row.addWidget(widget, stretch, Qt.AlignmentFlag.AlignBottom)
        self.body.addLayout(row)


class Banner(QLabel):
    """Shows the result of the last action at the top of a page."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("banner")
        self.setWordWrap(True)
        self.hide()

    def show_message(self, text: str, good: bool) -> None:
        self.setProperty("kind", "good" if good else "bad")
        self.style().unpolish(self)
        self.style().polish(self)
        self.setText(text)
        self.show()


class ChoiceBox(QComboBox):
    """A drop-down that keeps the user's choice when its options are refreshed."""

    def __init__(self, placeholder: str):
        super().__init__()
        self.setPlaceholderText(placeholder)

    def set_choices(self, choices: Iterable[tuple[str, str]]) -> None:
        """Replace the options with (value, text) pairs."""
        selected = self.currentData()
        self.blockSignals(True)
        self.clear()
        for value, text in choices:
            self.addItem(text, value)
        self.setCurrentIndex(self.findData(selected) if selected else -1)
        if self.currentIndex() < 0 and self.count() == 1:
            self.setCurrentIndex(0)
        self.blockSignals(False)


class DataTable(QTableWidget):
    """A read-only table where each row remembers the ID of its record."""

    def __init__(self, headers: Sequence[str], empty_text: str):
        super().__init__(0, len(headers))
        self._empty_text = empty_text
        self.setHorizontalHeaderLabels(list(headers))
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setHighlightSections(False)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(38)
        self.setShowGrid(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setTabKeyNavigation(False)
        self.setMinimumHeight(130)

    def set_rows(self, rows: Sequence[tuple[str, Sequence[object]]]) -> None:
        """Replace the rows with (record ID, cells) pairs, keeping the selection."""
        selected = self.selected_id()
        self.clearSelection()
        self.setCurrentCell(-1, -1)
        self.setRowCount(len(rows))
        for row, (record_id, cells) in enumerate(rows):
            for column, value in enumerate(cells):
                item = self._item(value)
                item.setData(Qt.ItemDataRole.UserRole, record_id)
                self.setItem(row, column, item)
            if record_id == selected:
                self.selectRow(row)
        self.viewport().update()

    def selected_id(self) -> str | None:
        row = self.currentRow()
        if row < 0 or not self.selectionModel().hasSelection():
            return None
        return self.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def filter_rows(self, text: str) -> None:
        """Hide every row that does not contain the text."""
        needle = text.strip().casefold()
        for row in range(self.rowCount()):
            cells = (self.item(row, c).text().casefold() for c in range(self.columnCount()))
            self.setRowHidden(row, not any(needle in cell for cell in cells))

    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if self.rowCount() == 0:
            painter = QPainter(self.viewport())
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(self.viewport().rect(), Qt.AlignmentFlag.AlignCenter, self._empty_text)

    @staticmethod
    def _item(value: object) -> QTableWidgetItem:
        if isinstance(value, Status):
            item = QTableWidgetItem(f"● {value.value}")
            item.setForeground(QColor(_STATUS_COLOURS[value]))
        else:
            item = QTableWidgetItem("-" if value in (None, "") else str(value))
        item.setToolTip(item.text())
        return item


class BayMap(QWidget):
    """Draws an area as painted bays with an LED above each one (UC09).

    A taken bay also shows a car, so the status does not depend on colour alone.
    """

    BAY_WIDTH = 46
    BAY_HEIGHT = 84
    MARGIN = 12

    def __init__(self, show_plates: bool):
        super().__init__()
        self._show_plates = show_plates
        self._area: ParkingArea | None = None
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_area(self, area: ParkingArea) -> None:
        self._area = area
        self.setAccessibleName(
            f"{area.name}: {area.available_spaces} of {area.capacity} spaces free"
        )
        self._fit_height()
        self.update()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_height()

    def sizeHint(self) -> QSize:
        return QSize(400, self.BAY_HEIGHT + 2 * self.MARGIN)

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and self._area:
            self.setToolTip(self._tooltip_at(event.pos().x(), event.pos().y()))
        return super().event(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        if self._area is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.ASPHALT))
        painter.drawRoundedRect(self.rect(), 6, 6)
        for index, space in enumerate(self._area.spaces):
            self._paint_bay(painter, self._bay_rect(index), space)

    def _paint_bay(self, painter: QPainter, bay: QRectF, space) -> None:
        painter.setPen(QPen(QColor(theme.PAINT), 2))
        painter.drawLine(bay.topLeft(), bay.bottomLeft())
        painter.drawLine(bay.topRight(), bay.bottomRight())
        centre = bay.center().x()

        painter.setPen(Qt.PenStyle.NoPen)
        is_green = space.led_status is LEDStatus.GREEN
        led = QColor(theme.LED_GREEN if is_green else theme.LED_RED)
        glow = QColor(led)
        glow.setAlpha(70)
        painter.setBrush(glow)
        painter.drawEllipse(QRectF(centre - 8, bay.top(), 16, 16))
        painter.setBrush(led)
        painter.drawEllipse(QRectF(centre - 4.5, bay.top() + 3.5, 9, 9))

        if space.occupied:
            painter.setBrush(QColor("#c9d1d7"))
            painter.drawRoundedRect(QRectF(centre - 12, bay.top() + 22, 24, 44), 8, 8)
            painter.setBrush(QColor("#56626c"))
            painter.drawRoundedRect(QRectF(centre - 9, bay.top() + 32, 18, 8), 3, 3)
            painter.drawRoundedRect(QRectF(centre - 9, bay.top() + 54, 18, 6), 3, 3)
        else:
            painter.setPen(QColor("#b4bcc2"))
            painter.setFont(theme.heading_font(16))
            painter.drawText(
                bay.adjusted(0, 18, 0, 0), Qt.AlignmentFlag.AlignCenter, str(space.number)
            )

    def _columns(self) -> int:
        return max(1, (self.width() - 2 * self.MARGIN) // self.BAY_WIDTH)

    def _bay_rect(self, index: int) -> QRectF:
        row, column = divmod(index, self._columns())
        return QRectF(
            self.MARGIN + column * self.BAY_WIDTH,
            self.MARGIN + row * self.BAY_HEIGHT,
            self.BAY_WIDTH,
            self.BAY_HEIGHT - 14,
        )

    def _fit_height(self) -> None:
        if self._area:
            rows = -(-self._area.capacity // self._columns())
            self.setFixedHeight(rows * self.BAY_HEIGHT + 2 * self.MARGIN - 14)

    def _tooltip_at(self, x: int, y: int) -> str:
        for index, space in enumerate(self._area.spaces):
            if self._bay_rect(index).contains(x, y):
                state = "taken" if space.occupied else "free"
                plate = f" by {space.plate_number}" if space.occupied and self._show_plates else ""
                return f"Space {space.number}: {state}{plate}"
        return ""
