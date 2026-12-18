"""Shared fixtures: an in-memory application, a fixed clock and one account per role."""

import os
from datetime import datetime, timedelta

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from campus_parking.application import Application  # noqa: E402
from campus_parking.models import UserRole  # noqa: E402
from campus_parking.services.security import Pbkdf2Hasher  # noqa: E402

PASSWORD = "Secret123"
EMAILS = {
    UserRole.STUDENT: "student@uni.example",
    UserRole.EMPLOYEE: "employee@uni.example",
    UserRole.ADMIN: "admin@uni.example",
    UserRole.GUARD: "guard@uni.example",
}


class FixedClock:
    """A clock the tests can move."""

    def __init__(self) -> None:
        self.now = datetime(2026, 10, 5, 9, 0)

    def __call__(self) -> datetime:
        return self.now

    @property
    def today(self):
        return self.now.date()

    def advance(self, days: int) -> None:
        self.now += timedelta(days=days)


class Campus:
    """The application with short helpers for the steps that many tests repeat."""

    def __init__(self, path=":memory:") -> None:
        self.clock = FixedClock()
        self.app = Application(path, self.clock, Pbkdf2Hasher(iterations=1))

    def add_accounts(self) -> None:
        for number, (role, email) in enumerate(EMAILS.items(), start=1):
            self.app.account_service.provision(
                role, f"Test {role.name.title()}", f"2025000{number}", email, PASSWORD
            )

    def log_in(self, role: UserRole) -> Application:
        self.app.accounts.login(EMAILS[role], PASSWORD)
        return self.app

    def add_area(self, name: str = "Main Gate", capacity: int = 2) -> str:
        return self.log_in(UserRole.ADMIN).areas.add(name, capacity).area_id

    def area(self, area_id: str):
        return next(a for a in self.app.areas.list_areas() if a.area_id == area_id)

    def request_permit(self, area_id: str, plate: str = "ABC 123"):
        app = self.log_in(UserRole.STUDENT)
        return app.permits.request(app.vehicles.register(plate).vehicle_id, area_id)

    def active_permit(self, area_id: str, plate: str = "ABC 123"):
        permit = self.request_permit(area_id, plate)
        return self.log_in(UserRole.ADMIN).permits.approve(permit.permit_id)

    def visitor(self, area_id: str, plate: str):
        app = self.log_in(UserRole.ADMIN)
        return app.permits.create_visitor(plate, area_id, self.clock.today)


@pytest.fixture
def campus():
    campus = Campus()
    campus.add_accounts()
    yield campus
    campus.app.close()
