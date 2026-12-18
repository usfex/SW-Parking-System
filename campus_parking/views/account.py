"""Profile and password page, available to every role."""

from ..application import Application
from .page import Page
from .widgets import Card, button, field, line_edit


class AccountPage(Page):
    title = "My account"
    subtitle = "Change your name or password."

    def __init__(self, app: Application):
        super().__init__(app)
        user = app.session.user
        details = Card("Profile", f"{user.role.value}. ID {user.university_id}. {user.email}")
        self.name = line_edit(max_length=80)
        self.name.setText(user.name)
        details.add_row(
            field("Full name", self.name), button("Save name", self.save_name, "primary")
        )
        self.body.addWidget(details)

        security = Card("Password", "Use at least 8 characters, with a letter and a digit.")
        self.current = line_edit(password=True)
        self.new = line_edit(password=True)
        self.repeated = line_edit(password=True)
        security.add_row(
            field("Current password", self.current),
            field("New password", self.new),
            field("Repeat new password", self.repeated),
            button("Change password", self.change_password, "primary"),
        )
        self.body.addWidget(security)
        self.body.addStretch()

    def save_name(self) -> None:
        self.attempt(
            lambda: self.app.accounts.update_name(self.name.text()),
            lambda _: "Your name is saved.",
        )

    def change_password(self) -> None:
        self.attempt(
            lambda: self.app.accounts.change_password(
                self.current.text(), self.new.text(), self.repeated.text()
            ),
            lambda _: "Your password is changed.",
        )
        for box in (self.current, self.new, self.repeated):
            box.clear()
