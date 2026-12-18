"""UI tests. They drive the real window without showing it."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from campus_parking.models import PermitStatus, UserRole, ViolationStatus
from campus_parking.views.admin import PermitRequestsPage, RecordsPage, ViolationsPage
from campus_parking.views.applicant import VehiclesAndPermitsPage
from campus_parking.views.availability import AvailabilityPage
from campus_parking.views.guard import GatePage, ReportViolationPage
from campus_parking.views.login import LoginView
from campus_parking.views.main_window import MainWindow, Workspace
from campus_parking.views.theme import apply_theme

from .conftest import EMAILS, PASSWORD


@pytest.fixture(scope="session")
def qt_app():
    application = QApplication.instance() or QApplication([])
    apply_theme(application)
    return application


@pytest.fixture
def window(qt_app, campus):
    campus.add_area("Main Gate", 2)
    window = MainWindow(campus.app)
    window.show()
    yield window
    window.close()
    window.deleteLater()
    qt_app.processEvents()


def click(widget, text: str) -> None:
    target = next(b for b in widget.findChildren(QPushButton) if b.text() == text)
    QTest.mouseClick(target, Qt.MouseButton.LeftButton)
    QApplication.processEvents()


def log_in(window, role: UserRole) -> Workspace:
    if isinstance(window.centralWidget(), Workspace):
        click(window.centralWidget(), "Log out")
    view = window.centralWidget()
    view.email.setText(EMAILS[role])
    view.password.setText(PASSWORD)
    click(view, "Log in")
    return window.centralWidget()


def open_page(workspace, page_class):
    click(workspace, page_class.title)
    return workspace.pages[page_class]


@pytest.mark.parametrize("role", list(UserRole))
def test_each_role_can_open_every_page_in_its_menu(window, role):
    workspace = log_in(window, role)
    for page_class in workspace.pages:
        page = open_page(workspace, page_class)
        assert page.isVisible()
        assert not page.banner.isVisible()


def test_menus_show_only_permitted_pages(window):
    assert GatePage not in log_in(window, UserRole.STUDENT).pages
    assert PermitRequestsPage not in log_in(window, UserRole.GUARD).pages
    assert VehiclesAndPermitsPage not in log_in(window, UserRole.ADMIN).pages


def test_wrong_password_shows_an_error_and_stays_on_the_login_screen(window):
    view = window.centralWidget()
    view.email.setText(EMAILS[UserRole.STUDENT])
    view.password.setText("Wrong123")
    click(view, "Log in")
    assert isinstance(window.centralWidget(), LoginView)
    assert "incorrect" in view.banner.text()


def test_sign_up_form_creates_an_account(window):
    view = window.centralWidget()
    click(view, "Create an account")
    view.name.setText("Mona Ali")
    view.university_id.setText("20259999")
    view.new_email.setText("mona@uni.example")
    view.new_password.setText(PASSWORD)
    view.repeated.setText(PASSWORD)
    click(view, "Create account")
    assert "ready" in view.banner.text()
    view.password.setText(PASSWORD)
    click(view, "Log in")
    assert isinstance(window.centralWidget(), Workspace)


def test_full_journey_from_vehicle_to_paid_fine(window, campus):
    page = open_page(log_in(window, UserRole.STUDENT), VehiclesAndPermitsPage)
    page.plate.setText("ABC 123")
    click(page, "Register vehicle")
    click(page, "Request permit")  # The only vehicle and the only area are preselected.
    assert page.permits.item(0, 4).text().endswith(PermitStatus.PENDING.value)

    page = open_page(log_in(window, UserRole.ADMIN), PermitRequestsPage)
    click(page, "Approve")
    assert "Select" in page.banner.text()
    page.table.selectRow(0)
    click(page, "Approve")
    assert "approved" in page.banner.text()
    assert page.table.rowCount() == 0

    workspace = log_in(window, UserRole.GUARD)
    page = open_page(workspace, GatePage)
    page.plate.setText("ABC 123")
    click(page, "Check entry")
    assert page.decision.text().startswith("Entry allowed")
    page.plate.setText("ZZZ 9")
    click(page, "Check entry")
    assert page.decision.text().startswith("Entry denied")
    page = open_page(workspace, ReportViolationPage)
    page.date.setDate(campus.clock.today)
    page.plate.setText("ABC 123")
    page.reason.setText("Parked across two spaces")
    click(page, "Send report")
    assert page.table.rowCount() == 1

    workspace = log_in(window, UserRole.ADMIN)
    page = open_page(workspace, ViolationsPage)
    page.table.selectRow(0)
    page.amount.setText("150")
    click(page, "Confirm with fine")
    click(page, "Mark paid")  # The row stays selected after the refresh.
    assert page.table.item(0, 4).text().endswith(ViolationStatus.PAID.value)
    page = open_page(workspace, RecordsPage)
    assert page.summary.text() == "1 of 2 spaces are in use"
    page.search.setText("zzz9")
    assert page.permits.isRowHidden(0)
    assert not page.gate_log.isRowHidden(0)


def test_revoke_asks_for_confirmation(window, campus, monkeypatch):
    campus.active_permit(campus.app.areas.list_areas()[0].area_id)
    page = open_page(log_in(window, UserRole.ADMIN), RecordsPage)
    page.permits.selectRow(0)
    monkeypatch.setattr(page, "confirm", lambda question: False)
    click(page, "Revoke permit")
    assert page.permits.item(0, 6).text().endswith("Active")
    monkeypatch.setattr(page, "confirm", lambda question: True)
    click(page, "Revoke permit")
    assert page.permits.item(0, 6).text().endswith("Revoked")


def test_plates_on_the_map_are_hidden_from_students(window, campus):
    area = campus.app.areas.list_areas()[0].area_id
    campus.visitor(area, "VST 1")
    campus.log_in(UserRole.GUARD).gate.enter("VST 1", area)
    for role, shown in ((UserRole.STUDENT, False), (UserRole.GUARD, True)):
        page = open_page(log_in(window, role), AvailabilityPage)
        bay_map = page._cards[area]._map
        centre = bay_map._bay_rect(0).center().toPoint()
        assert ("VST1" in bay_map._tooltip_at(centre.x(), centre.y())) is shown


def test_storage_problem_is_shown_on_the_page(window, campus):
    workspace = log_in(window, UserRole.STUDENT)
    campus.app.close()
    page = open_page(workspace, AvailabilityPage)
    assert page.banner.isVisible()
    assert "could not be used" in page.banner.text()
