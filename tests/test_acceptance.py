"""Automated acceptance tests. Each ID matches a test case in docs/TEST_PLAN.md."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from decimal import Decimal

import pytest

from campus_parking.application import Application
from campus_parking.models import (
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    PermitStatus,
    UserRole,
    ValidationError,
    ViolationStatus,
)

from .conftest import EMAILS, PASSWORD, Campus

STUDENT, EMPLOYEE, ADMIN, GUARD = (
    UserRole.STUDENT,
    UserRole.EMPLOYEE,
    UserRole.ADMIN,
    UserRole.GUARD,
)


class TestAT01CreateAccount:
    """FR1"""

    NEW = (STUDENT, "Mona Ali", "20259999", "mona@uni.example", PASSWORD, PASSWORD)

    def test_new_user_can_create_an_account_and_log_in(self, campus):
        user = campus.app.accounts.create_account(*self.NEW)
        assert user.role is STUDENT
        assert campus.app.accounts.login("MONA@uni.example", PASSWORD).user_id == user.user_id

    @pytest.mark.parametrize(
        "university_id, email",
        [("20258888", "mona@uni.example"), ("20259999", "other@uni.example")],
    )
    def test_duplicate_email_or_university_id_is_rejected(self, campus, university_id, email):
        campus.app.accounts.create_account(*self.NEW)
        with pytest.raises(BusinessRuleError):
            campus.app.accounts.create_account(
                STUDENT, "Someone", university_id, email, PASSWORD, PASSWORD
            )

    @pytest.mark.parametrize("missing", [1, 2, 3])
    def test_missing_information_is_rejected(self, campus, missing):
        details = list(self.NEW)
        details[missing] = "  "
        with pytest.raises(ValidationError):
            campus.app.accounts.create_account(*details)

    def test_nobody_can_sign_up_as_an_administrator(self, campus):
        with pytest.raises(ValidationError):
            campus.app.accounts.create_account(ADMIN, *self.NEW[1:])


class TestAT02Login:
    """FR2"""

    @pytest.mark.parametrize("role", list(UserRole))
    def test_correct_credentials_start_a_session(self, campus, role):
        assert campus.log_in(role).session.user.role is role

    @pytest.mark.parametrize(
        "email, password",
        [(EMAILS[STUDENT], "Wrong123"), ("nobody@uni.example", PASSWORD), ("", "")],
    )
    def test_incorrect_credentials_are_denied(self, campus, email, password):
        with pytest.raises(AuthenticationError, match="incorrect"):
            campus.app.accounts.login(email, password)
        assert not campus.app.session.is_active


class TestAT03RegisterVehicle:
    """FR3"""

    def test_vehicle_is_saved_for_its_owner(self, campus):
        app = campus.log_in(STUDENT)
        app.vehicles.register("abc-123")
        assert [v.plate_number for v in app.vehicles.my_vehicles()] == ["ABC123"]

    def test_registered_plate_is_rejected_in_any_spelling(self, campus):
        campus.log_in(STUDENT).vehicles.register("ABC 123")
        with pytest.raises(BusinessRuleError, match="already registered"):
            campus.log_in(EMPLOYEE).vehicles.register("abc-123")

    def test_third_vehicle_is_rejected(self, campus):
        app = campus.log_in(STUDENT)
        app.vehicles.register("AAA 1")
        app.vehicles.register("AAA 2")
        with pytest.raises(BusinessRuleError, match="limit"):
            app.vehicles.register("AAA 3")
        assert len(app.vehicles.my_vehicles()) == 2

    def test_login_is_required(self, campus):
        with pytest.raises(AuthenticationError):
            campus.app.vehicles.register("ABC 123")


class TestAT04RequestPermit:
    """FR4"""

    @pytest.mark.parametrize("role", [STUDENT, EMPLOYEE])
    def test_request_is_saved_as_pending(self, campus, role):
        area = campus.add_area()
        app = campus.log_in(role)
        vehicle = app.vehicles.register("ABC 123")
        app.permits.request(vehicle.vehicle_id, area)
        assert [p.status for p in app.permits.my_permits()] == [PermitStatus.PENDING]

    def test_second_request_for_the_same_vehicle_is_rejected(self, campus):
        area = campus.add_area()
        campus.request_permit(area)
        app = campus.log_in(STUDENT)
        with pytest.raises(BusinessRuleError, match="already has a regular permit"):
            app.permits.request(app.vehicles.my_vehicles()[0].vehicle_id, area)

    def test_user_cannot_request_a_permit_for_someone_elses_vehicle(self, campus):
        area = campus.add_area()
        vehicle = campus.log_in(STUDENT).vehicles.register("ABC 123")
        with pytest.raises(AuthorizationError):
            campus.log_in(EMPLOYEE).permits.request(vehicle.vehicle_id, area)


class TestAT05DecidePermit:
    """FR5"""

    def test_approved_permit_is_active_until_the_semester_ends(self, campus):
        permit = campus.active_permit(campus.add_area())
        assert permit.status is PermitStatus.ACTIVE
        assert permit.semester == "Fall 2026"
        assert permit.expiry_date == date(2027, 1, 31)

    def test_rejected_request_never_becomes_a_permit(self, campus):
        request = campus.request_permit(campus.add_area())
        app = campus.log_in(ADMIN)
        assert app.permits.reject(request.permit_id).status is PermitStatus.REJECTED
        with pytest.raises(BusinessRuleError, match="already been decided"):
            app.permits.approve(request.permit_id)

    @pytest.mark.parametrize("role", [STUDENT, EMPLOYEE, GUARD])
    def test_only_an_administrator_can_decide(self, campus, role):
        request = campus.request_permit(campus.add_area())
        with pytest.raises(AuthorizationError):
            campus.log_in(role).permits.approve(request.permit_id)


class TestAT06FreeSpaces:
    """FR6"""

    def test_free_spaces_are_capacity_minus_occupied(self, campus):
        area = campus.add_area(capacity=3)
        campus.visitor(area, "VST 1")
        campus.log_in(GUARD).gate.enter("VST 1", area)
        campus.app.accounts.logout()  # Visitors can read the counts without an account.
        shown = campus.area(area)
        assert (shown.capacity, shown.occupied_spaces, shown.available_spaces) == (3, 1, 2)

    def test_full_area_shows_zero(self, campus):
        area = campus.add_area(capacity=1)
        campus.visitor(area, "VST 1")
        campus.log_in(GUARD).gate.enter("VST 1", area)
        assert campus.area(area).available_spaces == 0


class TestAT07VisitorPermit:
    """FR7"""

    def test_permit_works_on_its_expiry_date_only(self, campus):
        area = campus.add_area()
        tomorrow = campus.clock.today + timedelta(days=1)
        campus.log_in(ADMIN).permits.create_visitor("VST 1", area, tomorrow)
        gate = campus.log_in(GUARD).gate
        assert not gate.enter("VST 1", area).allowed
        campus.clock.advance(days=1)
        assert gate.enter("VST 1", area).allowed
        gate.leave("VST 1", area)
        campus.clock.advance(days=1)
        assert not gate.enter("VST 1", area).allowed

    @pytest.mark.parametrize(
        "plate, expiry",
        [("", "2026-10-05"), ("VST 1", ""), ("VST 1", "05/10/2026"), ("VST 1", "2026-10-04")],
    )
    def test_missing_or_invalid_details_are_rejected(self, campus, plate, expiry):
        area = campus.add_area()
        with pytest.raises(ValidationError):
            campus.app.permits.create_visitor(plate, area, expiry)
        assert campus.app.permits.visitor_permits() == []

    def test_only_an_administrator_can_create_one(self, campus):
        area = campus.add_area()
        with pytest.raises(AuthorizationError):
            campus.log_in(GUARD).permits.create_visitor("VST 1", area, campus.clock.today)


class TestAT08GateDecision:
    """FR8"""

    def test_valid_permit_is_allowed(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        assert campus.log_in(GUARD).gate.enter("ABC 123", area).allowed

    def _assert_denied(self, campus, plate, area, reason):
        before = campus.area(area).occupied_spaces
        record = campus.log_in(GUARD).gate.enter(plate, area)
        assert not record.allowed
        assert reason in record.reason
        assert campus.area(area).occupied_spaces == before

    def test_no_permit_is_denied(self, campus):
        self._assert_denied(campus, "ZZZ 9", campus.add_area(), "No permit")

    def test_pending_permit_is_denied(self, campus):
        area = campus.add_area()
        campus.request_permit(area)
        self._assert_denied(campus, "ABC 123", area, "not been approved")

    def test_expired_permit_is_denied(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        campus.clock.advance(days=200)
        self._assert_denied(campus, "ABC 123", area, "expired")

    def test_revoked_permit_is_denied(self, campus):
        area = campus.add_area()
        permit = campus.active_permit(area)
        campus.app.permits.revoke(permit.permit_id)
        self._assert_denied(campus, "ABC 123", area, "revoked")

    def test_wrong_area_is_denied(self, campus):
        campus.active_permit(campus.add_area("Main Gate"))
        self._assert_denied(campus, "ABC 123", campus.add_area("Library"), "not valid for Library")

    def test_full_area_is_denied(self, campus):
        area = campus.add_area(capacity=1)
        campus.visitor(area, "VST 1")
        campus.visitor(area, "VST 2")
        campus.log_in(GUARD).gate.enter("VST 1", area)
        self._assert_denied(campus, "VST 2", area, "full")


class TestAT09Occupancy:
    """FR9"""

    def test_entry_adds_one_and_exit_removes_one(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        gate = campus.log_in(GUARD).gate
        gate.enter("ABC 123", area)
        assert campus.area(area).occupied_spaces == 1
        gate.leave("ABC 123", area)
        assert campus.area(area).occupied_spaces == 0

    def test_count_never_goes_below_zero(self, campus):
        area = campus.add_area()
        assert not campus.log_in(GUARD).gate.leave("ABC 123", area).allowed
        assert campus.area(area).occupied_spaces == 0

    def test_the_same_vehicle_is_not_counted_twice(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        gate = campus.log_in(GUARD).gate
        gate.enter("ABC 123", area)
        assert "already inside" in gate.enter("ABC 123", area).reason
        assert campus.area(area).occupied_spaces == 1

    def test_vehicle_can_leave_after_its_permit_expires(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        campus.log_in(GUARD).gate.enter("ABC 123", area)
        campus.clock.advance(days=200)
        assert campus.app.gate.leave("ABC 123", area).allowed


class TestAT10ReportViolation:
    """FR10"""

    def test_guard_can_report_a_violation(self, campus):
        app = campus.log_in(GUARD)
        app.violations.report("XYZ 9", "Blocked an exit", "2026-10-05")
        saved = app.violations.my_reports()[0]
        assert (saved.plate_number, saved.reason) == ("XYZ9", "Blocked an exit")
        assert saved.report_date == date(2026, 10, 5)
        assert saved.status is ViolationStatus.REPORTED

    @pytest.mark.parametrize(
        "plate, reason, day",
        [
            ("", "Blocked an exit", "2026-10-05"),
            ("XYZ 9", " ", "2026-10-05"),
            ("XYZ 9", "Blocked an exit", ""),
            ("XYZ 9", "Blocked an exit", "2026-10-06"),
        ],
    )
    def test_missing_details_or_a_future_date_are_rejected(self, campus, plate, reason, day):
        app = campus.log_in(GUARD)
        with pytest.raises(ValidationError):
            app.violations.report(plate, reason, day)
        assert app.violations.my_reports() == []

    def test_student_cannot_report(self, campus):
        with pytest.raises(AuthorizationError):
            campus.log_in(STUDENT).violations.report("XYZ 9", "Blocked an exit", "2026-10-05")


class TestAT11Fines:
    """FR11"""

    @pytest.fixture
    def report_id(self, campus):
        app = campus.log_in(GUARD)
        return app.violations.report("XYZ 9", "Blocked an exit", "2026-10-05").violation_id

    def test_confirm_sets_an_unpaid_fine_that_can_be_marked_paid(self, campus, report_id):
        app = campus.log_in(ADMIN)
        confirmed = app.violations.confirm(report_id, "150.50")
        assert confirmed.status is ViolationStatus.CONFIRMED
        assert (confirmed.fine.amount, confirmed.fine.paid) == (Decimal("150.50"), False)
        paid = app.violations.mark_paid(report_id)
        assert paid.status is ViolationStatus.PAID
        assert paid.fine.payment_date == campus.clock.today

    def test_dismissed_report_has_no_fine(self, campus, report_id):
        app = campus.log_in(ADMIN)
        assert app.violations.dismiss(report_id).fine is None
        with pytest.raises(BusinessRuleError):
            app.violations.mark_paid(report_id)

    @pytest.mark.parametrize("amount", ["", "abc", "0", "-5", "NaN", "1.234"])
    def test_invalid_fine_is_rejected(self, campus, report_id, amount):
        with pytest.raises(ValidationError):
            campus.log_in(ADMIN).violations.confirm(report_id, amount)

    @pytest.mark.parametrize("role", [GUARD, STUDENT])
    def test_only_an_administrator_can_change_fines(self, campus, report_id, role):
        app = campus.log_in(role)
        with pytest.raises(AuthorizationError):
            app.violations.confirm(report_id, "100")
        with pytest.raises(AuthorizationError):
            app.violations.mark_paid(report_id)


class TestAT12Records:
    """FR12"""

    def test_administrator_sees_every_record(self, campus):
        area = campus.add_area()
        campus.active_permit(area)
        guard = campus.log_in(GUARD)
        guard.gate.enter("ABC 123", area)
        guard.violations.report("ABC 123", "Blocked an exit", "2026-10-05")
        records = campus.log_in(ADMIN).records.overview()
        assert len(records.permits) == len(records.vehicles) == len(records.violations) == 1
        assert (records.spaces_in_use, records.total_spaces) == (1, 2)
        assert len(records.gate_log) == 1

    @pytest.mark.parametrize("role", [STUDENT, EMPLOYEE, GUARD])
    def test_other_roles_are_denied(self, campus, role):
        with pytest.raises(AuthorizationError):
            campus.log_in(role).records.overview()


class TestNonFunctional:
    def test_at13_free_spaces_load_quickly_for_50_users(self, tmp_path):
        """NFR1: 95% of requests finish within 3 seconds with 50 users at once."""
        path = tmp_path / "parking.db"
        campus = Campus(path)
        campus.add_accounts()
        for name in ("Main Gate", "Library", "Sports Centre"):
            campus.add_area(name, capacity=100)
        campus.app.close()

        def one_user(_: int) -> list[float]:
            app = Application(path)
            durations = []
            for _ in range(5):
                start = time.perf_counter()
                assert len(app.areas.list_areas()) == 3
                durations.append(time.perf_counter() - start)
            app.close()
            return durations

        with ThreadPoolExecutor(max_workers=50) as pool:
            durations = sorted(d for user in pool.map(one_user, range(50)) for d in user)
        assert durations[int(len(durations) * 0.95) - 1] <= 3

    def test_at14_passwords_are_never_stored_as_text(self, tmp_path):
        """NFR2"""
        path = tmp_path / "parking.db"
        campus = Campus(path)
        campus.add_accounts()
        campus.app.close()
        assert PASSWORD.encode() not in path.read_bytes()

    def test_at15_data_is_still_there_after_a_restart(self, tmp_path):
        """NFR5"""
        path = tmp_path / "parking.db"
        first = Campus(path)
        first.add_accounts()
        area = first.add_area()
        first.active_permit(area)
        guard = first.log_in(GUARD)
        guard.gate.enter("ABC 123", area)
        guard.violations.report("ABC 123", "Blocked an exit", "2026-10-05")
        first.app.close()

        second = Campus(path)
        records = second.log_in(ADMIN).records.overview()
        assert records.permits[0].status is PermitStatus.ACTIVE
        assert records.vehicles[0].plate_number == "ABC123"
        assert records.violations[0].reason == "Blocked an exit"
        assert records.areas[0].space_of("ABC123") is not None
        second.app.close()
