"""Tests for rules that span several objects: transactions, concurrency and extension points."""

import random
from concurrent.futures import ThreadPoolExecutor

import pytest

from campus_parking.application import Application
from campus_parking.demo_data import DEMO_ACCOUNTS, DEMO_PASSWORD, load_demo_data
from campus_parking.models import (
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    NotFoundError,
    StorageError,
    UserRole,
)
from campus_parking.services.gate import GateDevice
from campus_parking.services.security import Pbkdf2Hasher

from .conftest import EMAILS, PASSWORD, Campus, FixedClock


class RecordingGate(GateDevice):
    def __init__(self):
        self.received = []

    def send(self, record):
        self.received.append(record.allowed)


def test_gate_device_receives_every_decision():
    gate = RecordingGate()
    app = Application(":memory:", FixedClock(), Pbkdf2Hasher(1), gate)
    load_demo_data(app)
    gate.received.clear()
    app.accounts.login("guard@campus.example", DEMO_PASSWORD)
    area = app.areas.list_areas()[0].area_id
    app.gate.enter("ABC 1234", area)
    app.gate.enter("NOPE 1", area)
    assert gate.received == [True, False]
    app.close()


def test_demo_accounts_work():
    app = Application(":memory:", hasher=Pbkdf2Hasher(1))
    assert app.is_new
    load_demo_data(app)
    assert not app.is_new
    for role, _, _, email in DEMO_ACCOUNTS:
        assert app.accounts.login(email, DEMO_PASSWORD).role is role
    app.close()


def test_two_gates_cannot_fill_the_last_space_twice(tmp_path):
    path = tmp_path / "parking.db"
    campus = Campus(path)
    campus.add_accounts()
    area = campus.add_area(capacity=1)
    plates = [f"VST {n}" for n in range(1, 9)]
    for plate in plates:
        campus.visitor(area, plate)

    def drive_in(plate):
        other = Campus(path)
        allowed = other.log_in(UserRole.GUARD).gate.enter(plate, area).allowed
        other.app.close()
        return allowed

    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(drive_in, plates)) == 1
    assert campus.area(area).occupied_spaces == 1
    campus.app.close()


def test_failed_transaction_saves_nothing(campus):
    with pytest.raises(BusinessRuleError):
        with campus.app.database.transaction():
            campus.add_area("Library")
            raise BusinessRuleError("stop")
    assert campus.app.areas.list_areas() == []


def test_storage_problem_is_reported_instead_of_wrong_numbers(campus):
    campus.add_area()
    campus.app.close()
    with pytest.raises(StorageError):
        campus.app.areas.list_areas()


def test_damaged_database_file_is_reported(tmp_path):
    path = tmp_path / "parking.db"
    path.write_bytes(b"this is not a database" * 100)
    with pytest.raises(StorageError):
        Application(path)


def test_only_an_administrator_can_manage_areas(campus):
    area = campus.add_area()
    app = campus.log_in(UserRole.GUARD)
    with pytest.raises(AuthorizationError):
        app.areas.add("Library", 5)
    with pytest.raises(AuthorizationError):
        app.areas.change_capacity(area, 5)


def test_area_changes_are_saved(campus):
    area = campus.add_area("Main Gate", 2)
    with pytest.raises(BusinessRuleError, match="already an area"):
        campus.app.areas.add("main gate", 5)
    campus.app.areas.change_capacity(area, 5)
    assert campus.area(area).capacity == 5
    campus.app.areas.change_capacity(area, 1)
    assert campus.area(area).capacity == 1


def test_unknown_records_are_reported(campus):
    app = campus.log_in(UserRole.ADMIN)
    with pytest.raises(NotFoundError):
        app.permits.approve("PRM-9999")
    with pytest.raises(NotFoundError):
        app.violations.dismiss("VIO-9999")


def test_rejected_applicant_can_ask_again(campus):
    area = campus.add_area()
    request = campus.request_permit(area)
    campus.log_in(UserRole.ADMIN).permits.reject(request.permit_id)
    app = campus.log_in(UserRole.STUDENT)
    app.permits.request(app.vehicles.my_vehicles()[0].vehicle_id, area)
    assert len(app.permits.my_permits()) == 2


def test_visitor_permit_is_refused_when_the_car_already_has_one(campus):
    area = campus.add_area()
    campus.visitor(area, "VST 1")
    with pytest.raises(BusinessRuleError, match="already has an active permit"):
        campus.visitor(area, "VST-1")


def test_profile_and_password_changes_are_saved(campus):
    app = campus.log_in(UserRole.STUDENT)
    app.accounts.update_name("New Name")
    with pytest.raises(AuthenticationError):
        app.accounts.change_password("Wrong123", "Changed123", "Changed123")
    app.accounts.change_password(PASSWORD, "Changed123", "Changed123")
    with pytest.raises(AuthenticationError):
        app.accounts.login(EMAILS[UserRole.STUDENT], PASSWORD)
    assert app.accounts.login(EMAILS[UserRole.STUDENT], "Changed123").name == "New Name"


def test_owner_sees_only_their_own_violations(campus):
    campus.log_in(UserRole.STUDENT).vehicles.register("ABC 123")
    guard = campus.log_in(UserRole.GUARD)
    guard.violations.report("ABC 123", "Blocked an exit", "2026-10-05")
    guard.violations.report("XYZ 9", "Blocked an exit", "2026-10-05")
    mine = campus.log_in(UserRole.STUDENT).violations.against_me()
    assert [v.plate_number for v in mine] == ["ABC123"]


def test_counts_stay_correct_through_random_gate_traffic(campus):
    """Compares the system with a simple independent count after each of 600 events."""
    rng = random.Random(7)
    areas = [campus.add_area("Main Gate", 3), campus.add_area("Library", 2)]
    home = {f"VST{n}": areas[n % 2] for n in range(1, 11)}
    for plate, area in home.items():
        campus.visitor(area, plate)
    gate = campus.log_in(UserRole.GUARD).gate
    inside = {area: set() for area in areas}
    capacity = {areas[0]: 3, areas[1]: 2}
    for _ in range(600):
        plate, area = rng.choice(list(home)), rng.choice(areas)
        if rng.random() < 0.5:
            expected = (
                home[plate] == area
                and plate not in inside[area]
                and len(inside[area]) < capacity[area]
            )
            assert gate.enter(plate, area).allowed is expected
            if expected:
                inside[area].add(plate)
        else:
            expected = plate in inside[area]
            assert gate.leave(plate, area).allowed is expected
            inside[area].discard(plate)
        assert campus.area(area).occupied_spaces == len(inside[area])
