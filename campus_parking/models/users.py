"""User roles. Each class declares what it may do and creates the records it owns."""

from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal

from .enums import Action, UserRole
from .errors import AuthorizationError, BusinessRuleError
from .permit import RegularPermit, VisitorPermit
from .semester import SemesterCalendar
from .validation import normalise_email, normalise_university_id, require_text
from .vehicle import Vehicle
from .violation import Violation


class User(ABC):
    def __init__(self, user_id: str, name: str, university_id: str, email: str, password_hash: str):
        self._user_id = user_id
        self._name = require_text(name, "full name", 80)
        self._university_id = normalise_university_id(university_id)
        self._email = normalise_email(email)
        self._password_hash = password_hash

    @property
    def user_id(self) -> str:
        return self._user_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def university_id(self) -> str:
        return self._university_id

    @property
    def email(self) -> str:
        return self._email

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @property
    @abstractmethod
    def role(self) -> UserRole:
        """The role stored with the account."""

    @property
    @abstractmethod
    def permitted_actions(self) -> frozenset[Action]:
        """The protected operations this role may perform."""

    def can(self, action: Action) -> bool:
        return action in self.permitted_actions

    def update_profile(self, name: str) -> None:
        self._name = require_text(name, "full name", 80)

    def replace_password_hash(self, password_hash: str) -> None:
        self._password_hash = password_hash

    def __repr__(self) -> str:  # Never include the password hash.
        return f"{type(self).__name__}({self._user_id})"


class PermitApplicant(User, ABC):
    """Shared behaviour of students and employees."""

    MAX_VEHICLES = 2

    @property
    def permitted_actions(self) -> frozenset[Action]:
        return frozenset({Action.REGISTER_VEHICLE, Action.REQUEST_PERMIT})

    def register_vehicle(
        self, vehicle_id: str, plate_number: str, on_date: date, vehicles_owned: int
    ) -> Vehicle:
        if vehicles_owned >= self.MAX_VEHICLES:
            raise BusinessRuleError(
                f"You already have {self.MAX_VEHICLES} vehicles, which is the limit."
            )
        return Vehicle(vehicle_id, self.user_id, plate_number, on_date)

    def request_regular_permit(
        self, permit_id: str, vehicle: Vehicle, area_id: str, on_date: date
    ) -> RegularPermit:
        if vehicle.owner_id != self.user_id:
            raise AuthorizationError("You can only request permits for your own vehicles.")
        return RegularPermit(permit_id, vehicle.plate_number, area_id, on_date, self.user_id)


class Student(PermitApplicant):
    @property
    def role(self) -> UserRole:
        return UserRole.STUDENT


class UniversityEmployee(PermitApplicant):
    @property
    def role(self) -> UserRole:
        return UserRole.EMPLOYEE


class ParkingAdministrator(User):
    @property
    def role(self) -> UserRole:
        return UserRole.ADMIN

    @property
    def permitted_actions(self) -> frozenset[Action]:
        return frozenset(
            {
                Action.DECIDE_PERMIT,
                Action.CREATE_VISITOR_PERMIT,
                Action.MANAGE_AREAS,
                Action.MANAGE_FINES,
                Action.VIEW_RECORDS,
            }
        )

    def decide_permit(
        self, request: RegularPermit, approved: bool, on_date: date, calendar: SemesterCalendar
    ) -> None:
        if approved:
            request.approve(on_date, calendar.semester_for(on_date))
        else:
            request.deny(on_date)

    def create_visitor_permit(
        self, permit_id: str, plate_number: str, area_id: str, on_date: date, expiry_date: date
    ) -> VisitorPermit:
        return VisitorPermit(permit_id, plate_number, area_id, on_date, expiry_date)

    def review_violation(self, violation: Violation, fine_amount: Decimal | None) -> None:
        """Confirm the violation with a fine, or dismiss it when there is no amount."""
        if fine_amount is None:
            violation.dismiss()
        else:
            violation.confirm(fine_amount)


class SecurityGuard(User):
    @property
    def role(self) -> UserRole:
        return UserRole.GUARD

    @property
    def permitted_actions(self) -> frozenset[Action]:
        return frozenset({Action.OPERATE_GATE, Action.REPORT_VIOLATION})

    def report_violation(
        self, violation_id: str, plate_number: str, reason: str, report_date: date
    ) -> Violation:
        return Violation(violation_id, plate_number, reason, report_date, self.user_id)


_USER_CLASSES: dict[UserRole, type[User]] = {
    UserRole.STUDENT: Student,
    UserRole.EMPLOYEE: UniversityEmployee,
    UserRole.ADMIN: ParkingAdministrator,
    UserRole.GUARD: SecurityGuard,
}


def create_user(
    role: UserRole, user_id: str, name: str, university_id: str, email: str, password_hash: str
) -> User:
    """Create the right User subclass for a role."""
    return _USER_CLASSES[role](user_id, name, university_id, email, password_hash)
