"""Enumerations shared by the domain model."""

from enum import Enum


class UserRole(Enum):
    STUDENT = "Student"
    EMPLOYEE = "University employee"
    ADMIN = "Parking administrator"
    GUARD = "Security guard"


class Action(Enum):
    """Protected operations. Each user class declares which ones it may perform."""

    REGISTER_VEHICLE = "register a vehicle"
    REQUEST_PERMIT = "request a permit"
    DECIDE_PERMIT = "approve, reject or revoke permits"
    CREATE_VISITOR_PERMIT = "create visitor permits"
    MANAGE_AREAS = "manage parking areas"
    MANAGE_FINES = "review violations or change fines"
    VIEW_RECORDS = "view the parking records"
    OPERATE_GATE = "operate the gate"
    REPORT_VIOLATION = "report violations"


class PermitStatus(Enum):
    PENDING = "Pending"
    ACTIVE = "Active"
    REJECTED = "Rejected"
    EXPIRED = "Expired"
    REVOKED = "Revoked"


class ViolationStatus(Enum):
    REPORTED = "Reported"
    CONFIRMED = "Confirmed, unpaid"
    PAID = "Paid"
    DISMISSED = "Dismissed"


class AreaState(Enum):
    EMPTY = "Empty"
    AVAILABLE = "Available"
    FULL = "Full"


class LEDStatus(Enum):
    GREEN = "Green"
    RED = "Red"


class EntryExitType(Enum):
    ENTRY = "Entry"
    EXIT = "Exit"


class AccessDecision(Enum):
    ALLOW = "Allowed"
    DENY = "Denied"
