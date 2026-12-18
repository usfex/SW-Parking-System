"""First screen: public free-space board, login and sign-up (FR1, FR2, UC05)."""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME
from ..application import Application
from ..demo_data import DEMO_ACCOUNTS, DEMO_PASSWORD, has_demo_accounts
from ..models import ParkingError, UserRole
from .theme import LED_GREEN, LED_RED, app_icon, heading_font
from .widgets import Banner, ChoiceBox, button, field, label, line_edit

REFRESH_MS = 5000
FORM_WIDTH = 380


class FreeSpaceBoard(QWidget):
    """Like the sign at the campus entrance. Visitors can read it without an account."""

    def __init__(self, app: Application):
        super().__init__()
        self._app = app
        self._widgets: dict[str, tuple[QLabel, QLabel]] = {}
        self.setObjectName("board")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 44, 48, 36)
        layout.setSpacing(10)
        sign = QLabel()
        sign.setPixmap(app_icon().pixmap(64, 64))
        layout.addWidget(sign)
        name = label(APP_NAME, wrap=True)
        name.setFont(heading_font(34))
        layout.addWidget(name)
        layout.addWidget(label("Spaces free right now", "quiet"))
        layout.addSpacing(18)
        self._rows = QGridLayout()
        self._rows.setVerticalSpacing(14)
        self._rows.setHorizontalSpacing(14)
        self._rows.setColumnStretch(1, 1)
        layout.addLayout(self._rows)
        self._problem = label("", wrap=True)
        layout.addWidget(self._problem)
        layout.addStretch()
        timer = QTimer(self)
        timer.setInterval(REFRESH_MS)
        timer.timeout.connect(self.refresh)
        timer.start()
        self.refresh()

    def refresh(self) -> None:
        try:
            areas = self._app.areas.list_areas()
        except ParkingError as error:
            # Never leave old numbers on the board when the data cannot be read.
            self._problem.setText(str(error))
            for light, count in self._widgets.values():
                light.clear()
                count.setText("?")
            return
        self._problem.clear()
        for area in areas:
            if area.area_id not in self._widgets:
                self._add_row(area.area_id, area.name)
            light, count = self._widgets[area.area_id]
            free = area.available_spaces
            count.setText(str(free) if free else "Full")
            light.setText("●")
            light.setStyleSheet(f"color: {LED_GREEN if free else LED_RED};")

    def _add_row(self, area_id: str, area_name: str) -> None:
        row = self._rows.rowCount()
        light, name, count = label(""), label(area_name, wrap=True), label("")
        light.setFont(heading_font(22))
        name.setFont(heading_font(20))
        count.setFont(heading_font(34))
        self._rows.addWidget(light, row, 0)
        self._rows.addWidget(name, row, 1)
        self._rows.addWidget(count, row, 2, Qt.AlignmentFlag.AlignRight)
        self._widgets[area_id] = (light, count)


class LoginView(QWidget):
    logged_in = Signal()

    def __init__(self, app: Application):
        super().__init__()
        self._app = app
        self.setObjectName("page")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.board = FreeSpaceBoard(app)
        layout.addWidget(self.board, 1)

        column = QVBoxLayout()
        column.setContentsMargins(40, 40, 40, 40)
        column.addStretch()
        self.banner = Banner()
        self.banner.setFixedWidth(FORM_WIDTH)
        column.addWidget(self.banner, 0, Qt.AlignmentFlag.AlignHCenter)
        self.forms = QStackedWidget()
        self.forms.setFixedWidth(FORM_WIDTH)
        self.forms.addWidget(self._login_form())
        self.forms.addWidget(self._sign_up_form())
        column.addWidget(self.forms, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addStretch()
        layout.addLayout(column, 1)

    def _login_form(self) -> QWidget:
        form, layout = self._form("Log in")
        self.email = line_edit("name@university.edu")
        self.password = line_edit(password=True)
        self.email.returnPressed.connect(self.login)
        self.password.returnPressed.connect(self.login)
        layout.addWidget(field("Email address", self.email))
        layout.addWidget(field("Password", self.password))
        layout.addWidget(button("Log in", self.login, "primary"))
        layout.addWidget(button("Create an account", lambda: self.show_form(1), "link"))
        if has_demo_accounts(self._app):
            layout.addSpacing(14)
            layout.addWidget(label("Demo accounts: choose one to fill in the form.", "hint"))
            grid = QGridLayout()
            for index, (role, _, _, email) in enumerate(DEMO_ACCOUNTS):
                link = button(role.value, lambda email=email: self.fill_demo(email), "link")
                grid.addWidget(link, index // 2, index % 2, Qt.AlignmentFlag.AlignLeft)
            layout.addLayout(grid)
        layout.addStretch()
        return form

    def _sign_up_form(self) -> QWidget:
        form, layout = self._form("Create an account")
        self.role = ChoiceBox("Choose one")
        for role in (UserRole.STUDENT, UserRole.EMPLOYEE):
            self.role.addItem(role.value, role)
        self.role.setCurrentIndex(0)
        self.name = line_edit(max_length=80)
        self.university_id = line_edit("20250001", max_length=12)
        self.new_email = line_edit("name@university.edu")
        self.new_password = line_edit("8 or more characters, with a digit", password=True)
        self.repeated = line_edit(password=True)
        self.repeated.returnPressed.connect(self.create_account)
        for caption, editor in (
            ("I am a", self.role),
            ("Full name", self.name),
            ("University ID", self.university_id),
            ("Email address", self.new_email),
            ("Password", self.new_password),
            ("Repeat password", self.repeated),
        ):
            layout.addWidget(field(caption, editor))
        layout.addWidget(button("Create account", self.create_account, "primary"))
        layout.addWidget(button("Back to log in", lambda: self.show_form(0), "link"))
        layout.addStretch()
        return form

    @staticmethod
    def _form(title: str) -> tuple[QWidget, QVBoxLayout]:
        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(label(title, "title"))
        return form, layout

    def show_form(self, index: int) -> None:
        self.banner.hide()
        self.forms.setCurrentIndex(index)

    def fill_demo(self, email: str) -> None:
        self.email.setText(email)
        self.password.setText(DEMO_PASSWORD)

    def login(self) -> None:
        try:
            self._app.accounts.login(self.email.text(), self.password.text())
        except ParkingError as error:
            self.password.clear()
            self.banner.show_message(str(error), good=False)
            return
        self.logged_in.emit()

    def create_account(self) -> None:
        try:
            user = self._app.accounts.create_account(
                self.role.currentData(),
                self.name.text(),
                self.university_id.text(),
                self.new_email.text(),
                self.new_password.text(),
                self.repeated.text(),
            )
        except ParkingError as error:
            self.banner.show_message(str(error), good=False)
            return
        self.show_form(0)
        self.email.setText(user.email)
        self.password.setFocus()
        self.banner.show_message("Your account is ready. Log in to continue.", good=True)
        self.new_password.clear()
        self.repeated.clear()
