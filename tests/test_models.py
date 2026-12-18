"""Unit tests for the domain model."""

from datetime import date

import pytest

from campus_parking.models import (
    Action,
    AreaState,
    BusinessRuleError,
    LEDStatus,
    ParkingArea,
    Permit,
    PermitApplicant,
    SemesterCalendar,
    User,
    UserRole,
    ValidationError,
    create_user,
)
from campus_parking.models.validation import (
    normalise_email,
    normalise_plate,
    parse_capacity,
    validate_password,
)


def make_user(role: UserRole) -> User:
    return create_user(role, "USR-1", "Test User", "20250001", "test@uni.example", "secret-hash")


@pytest.mark.parametrize("abstract", [User, PermitApplicant, Permit])
def test_abstract_classes_cannot_be_created(abstract):
    with pytest.raises(TypeError):
        abstract()


def test_each_role_has_its_own_actions():
    users = {role: make_user(role) for role in UserRole}
    assert all(user.role is role for role, user in users.items())
    for action, allowed in {
        Action.REGISTER_VEHICLE: {UserRole.STUDENT, UserRole.EMPLOYEE},
        Action.DECIDE_PERMIT: {UserRole.ADMIN},
        Action.MANAGE_FINES: {UserRole.ADMIN},
        Action.OPERATE_GATE: {UserRole.GUARD},
    }.items():
        assert {role for role, user in users.items() if user.can(action)} == allowed


def test_private_data_is_protected():
    user = make_user(UserRole.STUDENT)
    with pytest.raises(AttributeError):
        user.password_hash = "changed"
    assert "secret-hash" not in repr(user)


@pytest.mark.parametrize(
    "typed, saved",
    [("abc-123", "ABC123"), (" a b c 1 ", "ABC1"), ("س ص ٤٥٦", "سص456")],
)
def test_plate_spellings_are_unified(typed, saved):
    assert normalise_plate(typed) == saved


@pytest.mark.parametrize("plate", ["", "  ", "A1", "ABCDEF", "ABC12345678", "AB@12"])
def test_invalid_plates(plate):
    with pytest.raises(ValidationError):
        normalise_plate(plate)


@pytest.mark.parametrize("email", ["", "name", "name@uni", "a b@uni.edu", "@uni.edu", "a@b..c"])
def test_invalid_emails(email):
    with pytest.raises(ValidationError):
        normalise_email(email)


@pytest.mark.parametrize("password", ["", "abc1234", "abcdefgh", "12345678"])
def test_weak_passwords(password):
    with pytest.raises(ValidationError):
        validate_password(password)


@pytest.mark.parametrize("capacity", ["", "two", 0, -1, 501, "1.5"])
def test_invalid_capacity(capacity):
    with pytest.raises(ValidationError):
        parse_capacity(capacity)


@pytest.mark.parametrize(
    "day, name, end",
    [
        (date(2026, 9, 1), "Fall 2026", date(2027, 1, 31)),
        (date(2027, 1, 31), "Fall 2026", date(2027, 1, 31)),
        (date(2027, 2, 1), "Spring 2027", date(2027, 6, 30)),
        (date(2027, 8, 31), "Summer 2027", date(2027, 8, 31)),
    ],
)
def test_semester_boundaries(day, name, end):
    semester = SemesterCalendar().semester_for(day)
    assert (semester.name, semester.end) == (name, end)
    assert semester.start <= day <= semester.end


class TestParkingArea:
    def test_state_follows_occupancy(self):
        area = ParkingArea.with_capacity("A", "Main Gate", 2)
        assert area.state is AreaState.EMPTY
        area.admit("AAA1")
        assert area.state is AreaState.AVAILABLE
        area.admit("AAA2")
        assert area.state is AreaState.FULL
        with pytest.raises(BusinessRuleError, match="full"):
            area.admit("AAA3")

    def test_led_is_red_only_while_the_space_is_taken(self):
        """AT-16 (UC09)"""
        area = ParkingArea.with_capacity("A", "Main Gate", 1)
        space = area.spaces[0]
        assert space.led_status is LEDStatus.GREEN
        area.admit("AAA1")
        assert space.led_status is LEDStatus.RED
        area.release("AAA1")
        assert space.led_status is LEDStatus.GREEN

    def test_shrinking_keeps_taken_spaces(self):
        area = ParkingArea.with_capacity("A", "Main Gate", 4)
        for plate in ("AAA1", "AAA2", "AAA3", "AAA4"):
            area.admit(plate)
        area.release("AAA1")
        area.release("AAA2")
        area.resize(2)
        assert [space.number for space in area.spaces] == [3, 4]
        with pytest.raises(BusinessRuleError):
            area.resize(1)
        area.resize(3)
        assert [space.number for space in area.spaces] == [1, 3, 4]
