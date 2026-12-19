"""Website tests. They send real requests, including ones a normal browser would never send."""

import re

import pytest

from campus_parking.models import UserRole
from campus_parking.services.security import Pbkdf2Hasher
from campus_parking.web.server import create_website, load_secret_key

from .conftest import EMAILS, PASSWORD, Campus


class Browser:
    """A visitor with their own cookies. It sends the form token the way a real page does."""

    def __init__(self, site):
        self._client = site.test_client()

    def get(self, path):
        return self._client.get(path, follow_redirects=True)

    def post(self, path, **fields):
        token = re.search(r'name="csrf" value="(\w+)"', self.get("/").text).group(1)
        return self._client.post(path, data={"csrf": token, **fields}, follow_redirects=True)

    def post_without_token(self, path, **fields):
        return self._client.post(path, data=fields)

    def log_in(self, role):
        return self.post("/login", email=EMAILS[role], password=PASSWORD)


@pytest.fixture
def campus(tmp_path):
    campus = Campus(tmp_path / "parking.db")
    campus.add_accounts()
    yield campus
    campus.app.close()


@pytest.fixture
def area(campus):
    return campus.add_area("Main Gate", 2)


@pytest.fixture
def site(campus, area, tmp_path):
    return create_website(
        tmp_path / "parking.db", "test-key", demo=False, clock=campus.clock, hasher=Pbkdf2Hasher(1)
    )


@pytest.fixture
def user(site):
    """Return a function that opens a logged-in browser for a role."""

    def log_in(role):
        browser = Browser(site)
        assert browser.log_in(role).status_code == 200
        return browser

    return log_in


def test_visitor_sees_free_spaces_without_an_account(site):
    page = Browser(site).get("/").text
    assert "Main Gate" in page
    assert "<strong>2</strong>" in page


def test_wrong_password_is_refused(site):
    response = Browser(site).post("/login", email=EMAILS[UserRole.STUDENT], password="Wrong123")
    assert response.status_code == 400
    assert "incorrect" in response.text


def test_sign_up_then_log_in(site):
    browser = Browser(site)
    details = {
        "name": "Mona Ali",
        "university_id": "20259999",
        "email": "mona@uni.example",
        "password": PASSWORD,
        "repeated": PASSWORD,
    }
    assert browser.post("/sign-up", role="ADMIN", **details).status_code == 400
    assert "ready" in browser.post("/sign-up", role="STUDENT", **details).text
    page = browser.post("/login", email="mona@uni.example", password=PASSWORD).text
    assert "Vehicles and permits" in page


@pytest.mark.parametrize("role", list(UserRole))
def test_every_menu_link_works_for_every_role(user, role):
    browser = user(role)
    links = re.findall(r'<a href="(/[\w-]+)"', browser.get("/").text)
    assert len(links) >= 4
    for link in links:
        assert browser.get(link).status_code == 200


def test_full_journey_from_vehicle_to_paid_fine(campus, area, user):
    student, admin, guard = map(user, (UserRole.STUDENT, UserRole.ADMIN, UserRole.GUARD))
    assert "ABC123 is registered" in student.post("/permits/register", plate="abc-123").text
    vehicle = campus.log_in(UserRole.STUDENT).vehicles.my_vehicles()[0].vehicle_id
    permit = student.post("/permits/request", vehicle=vehicle, area=area).text
    permit_id = re.search(r"PRM-\d+", permit).group()

    assert "Entry denied" in guard.post("/gate/enter", plate="ABC 123", area=area).text
    assert "is approved" in admin.post("/requests/approve", id=permit_id).text
    assert "Entry allowed" in guard.post("/gate/enter", plate="ABC 123", area=area).text
    assert "1 of 2 spaces taken" in student.get("/spaces").text

    report = guard.post("/report/send", plate="ABC 123", reason="Blocked exit", date="2026-10-05")
    violation_id = re.search(r"VIO-\d+", report.text).group()
    assert "150.00 EGP" in admin.post("/fines/confirm", id=violation_id, amount="150").text
    assert "marked paid" in admin.post("/fines/paid", id=violation_id).text
    assert "Paid" in student.get("/my-violations").text
    assert "Exit allowed" in guard.post("/gate/leave", plate="ABC 123", area=area).text


def test_a_rejected_form_keeps_what_the_user_typed(area, user):
    response = user(UserRole.ADMIN).post(
        "/visitors/create", plate="VST 77", area=area, expiry="2026-01-01"
    )
    assert response.status_code == 400
    assert "cannot be in the past" in response.text
    assert 'value="VST 77"' in response.text


class TestSecurity:
    @pytest.mark.parametrize("path", ["/records", "/gate", "/account"])
    def test_pages_need_a_login(self, site, path):
        assert "<h2>Log in</h2>" in Browser(site).get(path).text

    @pytest.mark.parametrize(
        "role, path, command",
        [
            (UserRole.STUDENT, "/records", "/requests/approve"),
            (UserRole.GUARD, "/fines", "/fines/confirm"),
            (UserRole.ADMIN, "/gate", "/gate/enter"),
        ],
    )
    def test_other_roles_are_refused_even_with_the_address(self, area, user, role, path, command):
        browser = user(role)
        fields = {"id": "VIO-0001", "amount": "1", "plate": "ABC 1", "area": area}
        assert browser.get(path).status_code == 403
        assert browser.post(command, **fields).status_code == 403

    def test_forms_from_another_website_are_refused(self, campus, user):
        browser = user(UserRole.STUDENT)
        for token in ({}, {"csrf": ""}, {"csrf": "wrong"}, {"csrf": "é"}):
            response = browser.post_without_token("/permits/register", plate="ABC 1", **token)
            assert response.status_code == 400
        assert campus.log_in(UserRole.STUDENT).vehicles.my_vehicles() == []

    def test_typed_text_cannot_become_page_code(self, user):
        attack = "<script>alert(1)</script>"
        guard = user(UserRole.GUARD)
        guard.post("/report/send", plate="ABC 1", reason=attack, date="2026-10-05")
        page = user(UserRole.ADMIN).get("/fines").text
        assert attack not in page
        assert "&lt;script&gt;" in page

    def test_students_cannot_see_the_plates_of_parked_cars(self, campus, area, user):
        campus.visitor(area, "VST 1")
        campus.log_in(UserRole.GUARD).gate.enter("VST 1", area)
        assert "VST1" not in user(UserRole.STUDENT).get("/spaces").text
        assert "VST1" in user(UserRole.GUARD).get("/spaces").text

    def test_two_people_never_share_a_session(self, user):
        student, admin = user(UserRole.STUDENT), user(UserRole.ADMIN)
        assert "Test Admin" in admin.get("/account").text
        assert "Test Student" in student.get("/account").text

    def test_logout_ends_the_session(self, user):
        browser = user(UserRole.ADMIN)
        browser.post("/logout")
        assert "<h2>Log in</h2>" in browser.get("/records").text

    def test_secret_key_is_created_once(self, tmp_path):
        path = tmp_path / "website.key"
        key = load_secret_key(path)
        assert len(key) == 64
        assert load_secret_key(path) == key

    def test_unknown_addresses_show_a_friendly_page(self, user):
        browser = user(UserRole.ADMIN)
        assert browser.get("/nothing").status_code == 404
        assert browser.post("/areas/explode").status_code == 404
