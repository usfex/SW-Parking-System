"""Free spaces in every area, with one LED per space (FR6, UC05, UC09)."""

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from ..application import Application
from ..models import Action, AreaState, ParkingArea
from .page import Page
from .theme import heading_font
from .widgets import BayMap, Card, label

REFRESH_MS = 5000


class AreaCard(Card):
    def __init__(self, show_plates: bool):
        super().__init__()
        self._name = label("", "heading")
        self._count = label("")
        self._count.setFont(heading_font(22))
        self._detail = label("", "hint")
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addWidget(self._name)
        names.addWidget(self._detail)
        top = QHBoxLayout()
        top.addLayout(names, 1)
        top.addWidget(self._count)
        self.body.addLayout(top)
        self._map = BayMap(show_plates)
        self.body.addWidget(self._map)

    def set_area(self, area: ParkingArea) -> None:
        self._name.setText(area.name)
        self._detail.setText(f"{area.occupied_spaces} of {area.capacity} spaces taken")
        full = area.state is AreaState.FULL
        self._count.setText("Full" if full else f"{area.available_spaces} free")
        self._map.set_area(area)


class AvailabilityPage(Page):
    title = "Free spaces"
    subtitle = "A green light means the space is free. A red light and a car mean it is taken."

    def __init__(self, app: Application):
        super().__init__(app)
        user = app.session.user
        self._show_plates = user.can(Action.OPERATE_GATE) or user.can(Action.VIEW_RECORDS)
        self._cards: dict[str, AreaCard] = {}
        holder = QWidget()
        holder.setObjectName("scrollBody")
        self._list = QVBoxLayout(holder)
        self._list.setContentsMargins(0, 0, 6, 0)
        self._list.setSpacing(14)
        self._list.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(holder)
        self.body.addWidget(scroll, 1)

        timer = QTimer(self)
        timer.setInterval(REFRESH_MS)
        timer.timeout.connect(self._auto_refresh)
        timer.start()

    def refresh(self) -> None:
        for area in self.app.areas.list_areas():
            if area.area_id not in self._cards:
                card = AreaCard(self._show_plates)
                self._cards[area.area_id] = card
                self._list.insertWidget(self._list.count() - 1, card)
            self._cards[area.area_id].set_area(area)

    def _auto_refresh(self) -> None:
        """Pick up changes made in other windows that use the same database."""
        if self.isVisible() and self.reload():
            self.banner.hide()
