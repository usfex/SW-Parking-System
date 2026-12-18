"""The application window: the login screen, then the pages for the user's role."""

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME
from ..application import Application
from ..models import Action
from .account import AccountPage
from .admin import AreasPage, PermitRequestsPage, RecordsPage, ViolationsPage, VisitorPermitsPage
from .applicant import MyViolationsPage, VehiclesAndPermitsPage
from .availability import AvailabilityPage
from .guard import GatePage, ReportViolationPage
from .login import LoginView
from .page import Page
from .widgets import button, label

# Each page, with the action a user must be allowed to perform to see it (None: everyone).
_NAVIGATION: tuple[tuple[type[Page], Action | None], ...] = (
    (VehiclesAndPermitsPage, Action.REQUEST_PERMIT),
    (MyViolationsPage, Action.REGISTER_VEHICLE),
    (GatePage, Action.OPERATE_GATE),
    (ReportViolationPage, Action.REPORT_VIOLATION),
    (PermitRequestsPage, Action.DECIDE_PERMIT),
    (VisitorPermitsPage, Action.CREATE_VISITOR_PERMIT),
    (ViolationsPage, Action.MANAGE_FINES),
    (AreasPage, Action.MANAGE_AREAS),
    (RecordsPage, Action.VIEW_RECORDS),
    (AvailabilityPage, None),
    (AccountPage, None),
)


class Workspace(QWidget):
    """Sidebar and pages for the logged-in user."""

    def __init__(self, app: Application, on_logout: Callable[[], None]):
        super().__init__()
        user = app.session.user
        self.pages: dict[type[Page], Page] = {}
        self._menu_buttons: dict[type[Page], QPushButton] = {}
        self._stack = QStackedWidget()

        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        sidebar.setFixedWidth(232)
        menu = QVBoxLayout(sidebar)
        menu.setContentsMargins(0, 20, 0, 14)
        menu.setSpacing(2)
        for text, name in ((user.name, "heading"), (user.role.value, "quiet")):
            line = label(text, name, wrap=True)
            line.setContentsMargins(22, 0, 12, 0)
            menu.addWidget(line)
        menu.addSpacing(18)

        group = QButtonGroup(self)
        for page_class, action in _NAVIGATION:
            if action is not None and not user.can(action):
                continue
            page = page_class(app)
            page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
            self.pages[page_class] = page
            self._stack.addWidget(page)
            item = button(page.title, lambda target=page_class: self.show_page(target))
            item.setCheckable(True)
            group.addButton(item)
            self._menu_buttons[page_class] = item
            menu.addWidget(item)
        menu.addStretch()
        menu.addWidget(button("Log out", on_logout))

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(sidebar)
        layout.addWidget(self._stack, 1)
        self.show_page(next(iter(self.pages)))

    def show_page(self, page_class: type[Page]) -> None:
        page = self.pages[page_class]
        self._menu_buttons[page_class].setChecked(True)
        page.open()
        self._stack.setCurrentWidget(page)


class MainWindow(QMainWindow):
    def __init__(self, app: Application):
        super().__init__()
        self._app = app
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1040, 720)
        self.resize(1200, 800)
        self.show_login()

    def show_login(self) -> None:
        self._app.accounts.logout()
        view = LoginView(self._app)
        # Queued, so the login view is not deleted while its own click is being handled.
        view.logged_in.connect(self.show_workspace, Qt.ConnectionType.QueuedConnection)
        self.setCentralWidget(view)
        view.email.setFocus()

    def show_workspace(self) -> None:
        self.setCentralWidget(Workspace(self._app, self.show_login))
