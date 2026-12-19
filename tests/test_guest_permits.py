"""One-time guest permits, created without an account."""

import re
import sqlite3

import pytest

from campus_parking.application import Application
from campus_parking.models import BusinessRuleError, PermitStatus, UserRole, ValidationError
from campus_parking.services.security import Pbkdf2Hasher
from campus_parking.web.server import create_website

from .conftest import Campus
from .test_web import Browser


def permits(campus):
    return campus.log_in(UserRole.ADMIN).records.overview().permits


def test_guest_gets_a_numbered_permit_for_today_without_logging_in(campus):
    area = campus.add_area()
    campus.app.accounts.logout()
    permit = campus.app.guests.create_permit("gst-1", area)
    assert re.fullmatch(r"PRM-\d{4}", permit.permit_id)
    assert permit.expiry_date == campus.clock.today
    assert [(p.kind, p.plate_number) for p in permits(campus)] == [("Guest", "GST1")]


@pytest.mark.parametrize("plate, has_area", [("", True), ("GST 1", False)])
def test_missing_details_are_rejected(campus, plate, has_area):
    area = campus.add_area()
    with pytest.raises(ValidationError):
        campus.app.guests.create_permit(plate, area if has_area else "")


def test_a_full_area_gives_no_permit(campus):
    area = campus.add_area(capacity=1)
    campus.visitor(area, "VST 1")
    campus.log_in(UserRole.GUARD).gate.enter("VST 1", area)
    with pytest.raises(BusinessRuleError, match="no free space"):
        campus.app.guests.create_permit("GST 1", area)
    assert campus.app.guests.open_areas() == []


def test_guests_who_have_not_arrived_count_as_spaces_for_today_only(campus):
    area = campus.add_area(capacity=1)
    campus.app.guests.create_permit("GST 1", area)
    with pytest.raises(BusinessRuleError, match="no free space"):
        campus.app.guests.create_permit("GST 2", area)
    campus.clock.advance(days=1)
    campus.app.guests.create_permit("GST 2", area)


def test_entry_deletes_the_permit(campus):
    area = campus.add_area()
    permit = campus.app.guests.create_permit("GST 1", area)
    gate = campus.log_in(UserRole.GUARD).gate
    record = gate.enter("GST 1", area)
    assert record.allowed
    assert permit.permit_id in record.reason
    assert permits(campus) == []

    gate = campus.log_in(UserRole.GUARD).gate
    assert gate.leave("GST 1", area).allowed
    assert "No permit" in gate.enter("GST 1", area).reason


def test_a_refused_entry_keeps_the_permit(campus):
    area, other = campus.add_area(), campus.add_area("Library")
    campus.app.guests.create_permit("GST 1", area)
    assert not campus.log_in(UserRole.GUARD).gate.enter("GST 1", other).allowed
    assert len(permits(campus)) == 1


def test_permits_from_an_administrator_are_not_deleted(campus):
    area = campus.add_area()
    campus.visitor(area, "VST 1")
    assert campus.log_in(UserRole.GUARD).gate.enter("VST 1", area).allowed
    assert len(permits(campus)) == 1


def test_permit_works_on_its_day_only(campus):
    area = campus.add_area()
    campus.app.guests.create_permit("GST 1", area)
    campus.clock.advance(days=1)
    assert "expired" in campus.log_in(UserRole.GUARD).gate.enter("GST 1", area).reason


class TestOnePermitForEachPlate:
    def _assert_refused(self, campus, plate, area, reason):
        with pytest.raises(BusinessRuleError, match=reason):
            campus.app.guests.create_permit(plate, area)

    def test_second_guest_permit(self, campus):
        area, other = campus.add_area(), campus.add_area("Library")
        campus.app.guests.create_permit("GST 1", area)
        self._assert_refused(campus, "gst-1", other, "already has a permit")

    def test_car_with_another_kind_of_permit(self, campus):
        area = campus.add_area()
        campus.visitor(area, "VST 1")
        campus.request_permit(area, "ABC 123")
        self._assert_refused(campus, "VST 1", area, "already has a permit")
        self._assert_refused(campus, "ABC 123", area, "already has a permit")

    def test_car_that_is_inside_or_has_left_today(self, campus):
        area = campus.add_area()
        campus.app.guests.create_permit("GST 1", area)
        gate = campus.log_in(UserRole.GUARD).gate
        gate.enter("GST 1", area)
        self._assert_refused(campus, "GST 1", area, "already inside")
        gate.leave("GST 1", area)
        self._assert_refused(campus, "GST 1", area, "already used the parking today")
        campus.clock.advance(days=1)
        campus.app.guests.create_permit("GST 1", area)

    def test_revoked_permit_cannot_be_replaced(self, campus):
        area = campus.add_area()
        permit = campus.app.guests.create_permit("GST 1", area)
        campus.log_in(UserRole.ADMIN).permits.revoke(permit.permit_id)
        self._assert_refused(campus, "GST 1", area, "revoked")


def test_files_from_older_versions_still_open(tmp_path):
    path = tmp_path / "old.db"
    campus = Campus(path)
    campus.add_accounts()
    area = campus.add_area()
    campus.visitor(area, "VST 1")
    campus.app.close()
    with sqlite3.connect(path) as connection:
        connection.execute("ALTER TABLE permits DROP COLUMN single_use")
    connection.close()

    campus.app = Application(path, campus.clock, Pbkdf2Hasher(iterations=1))
    campus.app.guests.create_permit("GST 1", area)
    assert [(p.kind, p.status) for p in permits(campus)] == [
        ("Guest", PermitStatus.ACTIVE),
        ("Visitor", PermitStatus.ACTIVE),
    ]
    campus.app.close()


def test_website_journey_from_login_page_to_gate(tmp_path):
    path = tmp_path / "parking.db"
    campus = Campus(path)
    campus.add_accounts()
    area = campus.add_area(capacity=1)
    site = create_website(path, "key", demo=False, clock=campus.clock, hasher=Pbkdf2Hasher(1))
    guest, guard = Browser(site), Browser(site)
    assert 'href="/guest"' in guest.get("/").text
    assert "Main Gate (1 free)" in guest.get("/guest").text
    page = guest.post("/guest", plate="GST 1", area=area).text
    number = re.search(r"(PRM-\d+) is your permit number", page).group(1)
    assert "no free spaces for guests" in guest.get("/guest").text

    refused = guest.post("/guest", plate="GST 1", area=area)
    assert refused.status_code == 400
    assert "already has a permit" in refused.text
    assert guest.post_without_token("/guest", plate="GST 2", area=area).status_code == 400

    guard.log_in(UserRole.GUARD)
    entered = guard.post("/gate/enter", plate="GST 1", area=area).text
    assert f"Guest permit {number} is used and deleted" in entered
    campus.app.close()
