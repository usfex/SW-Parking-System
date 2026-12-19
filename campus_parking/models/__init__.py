"""Domain model: entities and the rules they protect. No database or UI code."""

from .access import AccessRecord
from .enums import (
    AccessDecision,
    Action,
    AreaState,
    EntryExitType,
    LEDStatus,
    PermitStatus,
    UserRole,
    ViolationStatus,
)
from .errors import (
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    NotFoundError,
    ParkingError,
    StorageError,
    ValidationError,
)
from .parking import ParkingArea, ParkingSpace
from .permit import GuestPermit, Permit, RegularPermit, VisitorPermit
from .semester import Semester, SemesterCalendar
from .users import (
    ParkingAdministrator,
    PermitApplicant,
    SecurityGuard,
    Student,
    UniversityEmployee,
    User,
    create_user,
)
from .vehicle import Vehicle
from .violation import Fine, Violation

__all__ = [
    "AccessDecision",
    "AccessRecord",
    "Action",
    "AreaState",
    "AuthenticationError",
    "AuthorizationError",
    "BusinessRuleError",
    "EntryExitType",
    "Fine",
    "GuestPermit",
    "LEDStatus",
    "NotFoundError",
    "ParkingAdministrator",
    "ParkingArea",
    "ParkingError",
    "ParkingSpace",
    "Permit",
    "PermitApplicant",
    "PermitStatus",
    "RegularPermit",
    "SecurityGuard",
    "Semester",
    "SemesterCalendar",
    "StorageError",
    "Student",
    "UniversityEmployee",
    "User",
    "UserRole",
    "ValidationError",
    "Vehicle",
    "Violation",
    "ViolationStatus",
    "VisitorPermit",
    "create_user",
]
