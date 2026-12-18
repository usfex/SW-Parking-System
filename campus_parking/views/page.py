"""Base class for the pages in the main window."""

from collections.abc import Callable
from typing import TypeVar

from PySide6.QtWidgets import QMessageBox, QVBoxLayout, QWidget

from ..application import Application
from ..models import ParkingError
from .widgets import Banner, label

Result = TypeVar("Result")


class Page(QWidget):
    title = ""
    subtitle = ""

    def __init__(self, app: Application):
        super().__init__()
        self.app = app
        self.setObjectName("page")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(28, 22, 28, 22)
        self.body.setSpacing(14)
        self.body.addWidget(label(self.title, "title"))
        self.body.addWidget(label(self.subtitle, "subtitle", wrap=True))
        self.banner = Banner()
        self.body.addWidget(self.banner)

    def open(self) -> None:
        """Called whenever the user switches to this page."""
        self.banner.hide()
        self.reload()

    def reload(self) -> bool:
        """Refresh the page. A storage problem is shown, not hidden behind old numbers."""
        try:
            self.refresh()
        except ParkingError as error:
            self.banner.show_message(str(error), good=False)
            return False
        return True

    def refresh(self) -> None:
        """Load current data from the controllers. Pages override this."""

    def attempt(
        self, action: Callable[[], Result], success: Callable[[Result], str]
    ) -> Result | None:
        """Run a controller action, then show either its result or the reason it failed."""
        try:
            result = action()
        except ParkingError as error:
            self.banner.show_message(str(error), good=False)
            return None
        if self.reload():
            self.banner.show_message(success(result), good=True)
        return result

    def selected(self, table, what: str) -> str | None:
        record_id = table.selected_id()
        if record_id is None:
            self.banner.show_message(f"Select {what} in the table first.", good=False)
        return record_id

    def confirm(self, question: str) -> bool:
        answer = QMessageBox.question(self, "Please confirm", question)
        return answer == QMessageBox.StandardButton.Yes
