"""SQLite versions of the repository contracts."""

import sqlite3
from datetime import date, datetime
from decimal import Decimal

from ..models import (
    AccessDecision,
    AccessRecord,
    EntryExitType,
    Fine,
    GuestPermit,
    NotFoundError,
    ParkingArea,
    ParkingSpace,
    Permit,
    PermitStatus,
    RegularPermit,
    User,
    UserRole,
    Vehicle,
    Violation,
    ViolationStatus,
    VisitorPermit,
    create_user,
)
from .database import Database
from .interfaces import (
    AccessRecordRepository,
    ParkingAreaRepository,
    PermitRepository,
    UserRepository,
    VehicleRepository,
    ViolationRepository,
)


def _to_text(value: date | None) -> str | None:
    return value.isoformat() if value else None


def _to_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


class _SqliteRepository:
    _prefix: str

    def __init__(self, database: Database):
        self._db = database

    def next_id(self) -> str:
        return self._db.next_id(self._prefix)


class SqliteUserRepository(_SqliteRepository, UserRepository):
    _prefix = "USR"

    def add(self, user: User) -> None:
        self._db.execute(
            "INSERT INTO users (user_id, role, name, university_id, email, password_hash) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                user.user_id,
                user.role.name,
                user.name,
                user.university_id,
                user.email,
                user.password_hash,
            ),
        )

    def update(self, user: User) -> None:
        self._db.execute(
            "UPDATE users SET name = ?, password_hash = ? WHERE user_id = ?",
            (user.name, user.password_hash, user.user_id),
        )

    def find_by_id(self, user_id: str) -> User | None:
        return self._find("user_id = ?", user_id)

    def find_by_email(self, email: str) -> User | None:
        return self._find("email = ?", email)

    def find_by_university_id(self, university_id: str) -> User | None:
        return self._find("university_id = ?", university_id)

    def list_all(self) -> list[User]:
        return [self._load(row) for row in self._db.execute("SELECT * FROM users ORDER BY user_id")]

    def _find(self, condition: str, value: str) -> User | None:
        rows = self._db.execute(f"SELECT * FROM users WHERE {condition}", (value,))
        return self._load(rows[0]) if rows else None

    @staticmethod
    def _load(row: sqlite3.Row) -> User:
        return create_user(
            UserRole[row["role"]],
            row["user_id"],
            row["name"],
            row["university_id"],
            row["email"],
            row["password_hash"],
        )


class SqliteVehicleRepository(_SqliteRepository, VehicleRepository):
    _prefix = "VEH"

    def add(self, vehicle: Vehicle) -> None:
        self._db.execute(
            "INSERT INTO vehicles (vehicle_id, owner_id, plate_number, registration_date) "
            "VALUES (?, ?, ?, ?)",
            (
                vehicle.vehicle_id,
                vehicle.owner_id,
                vehicle.plate_number,
                _to_text(vehicle.registration_date),
            ),
        )

    def get(self, vehicle_id: str) -> Vehicle:
        vehicles = self._select("WHERE vehicle_id = ?", vehicle_id)
        if not vehicles:
            raise NotFoundError("That vehicle is not registered.")
        return vehicles[0]

    def find_by_plate(self, plate_number: str) -> Vehicle | None:
        vehicles = self._select("WHERE plate_number = ?", plate_number)
        return vehicles[0] if vehicles else None

    def list_by_owner(self, owner_id: str) -> list[Vehicle]:
        return self._select("WHERE owner_id = ? ORDER BY rowid", owner_id)

    def list_all(self) -> list[Vehicle]:
        return self._select("ORDER BY rowid")

    def _select(self, clause: str, *parameters: str) -> list[Vehicle]:
        return [
            Vehicle(
                row["vehicle_id"],
                row["owner_id"],
                row["plate_number"],
                date.fromisoformat(row["registration_date"]),
            )
            for row in self._db.execute(f"SELECT * FROM vehicles {clause}", parameters)
        ]


class SqlitePermitRepository(_SqliteRepository, PermitRepository):
    _prefix = "PRM"

    def add(self, permit: Permit) -> None:
        applicant_id = permit.applicant_id if isinstance(permit, RegularPermit) else None
        self._db.execute(
            "INSERT INTO permits (permit_id, kind, plate_number, area_id, issue_date, status, "
            "applicant_id, single_use) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                permit.permit_id,
                "Regular" if isinstance(permit, RegularPermit) else "Visitor",
                permit.plate_number,
                permit.area_id,
                _to_text(permit.issue_date),
                permit.status.name,
                applicant_id,
                permit.single_use,
            ),
        )
        self.update(permit)

    def update(self, permit: Permit) -> None:
        regular = permit if isinstance(permit, RegularPermit) else None
        self._db.execute(
            "UPDATE permits SET status = ?, expiry_date = ?, semester = ?, decision_date = ? "
            "WHERE permit_id = ?",
            (
                permit.status.name,
                _to_text(permit.expiry_date),
                regular.semester if regular else "",
                _to_text(regular.decision_date) if regular else None,
                permit.permit_id,
            ),
        )

    def delete(self, permit_id: str) -> None:
        self._db.execute("DELETE FROM permits WHERE permit_id = ?", (permit_id,))

    def get(self, permit_id: str) -> Permit:
        permits = self._select("WHERE permit_id = ?", permit_id)
        if not permits:
            raise NotFoundError("That permit does not exist.")
        return permits[0]

    def list_by_plate(self, plate_number: str) -> list[Permit]:
        return self._select("WHERE plate_number = ? ORDER BY rowid DESC", plate_number)

    def list_all(self) -> list[Permit]:
        return self._select("ORDER BY rowid DESC")

    def _select(self, clause: str, *parameters: str) -> list[Permit]:
        rows = self._db.execute(f"SELECT * FROM permits {clause}", parameters)
        return [self._load(row) for row in rows]

    @staticmethod
    def _load(row: sqlite3.Row) -> Permit:
        issue_date = date.fromisoformat(row["issue_date"])
        status = PermitStatus[row["status"]]
        if row["kind"] == "Visitor":
            visitor = GuestPermit if row["single_use"] else VisitorPermit
            return visitor(
                row["permit_id"],
                row["plate_number"],
                row["area_id"],
                issue_date,
                date.fromisoformat(row["expiry_date"]),
                status,
            )
        return RegularPermit(
            row["permit_id"],
            row["plate_number"],
            row["area_id"],
            issue_date,
            row["applicant_id"],
            _to_date(row["expiry_date"]),
            status,
            row["semester"],
            _to_date(row["decision_date"]),
        )


class SqliteParkingAreaRepository(_SqliteRepository, ParkingAreaRepository):
    _prefix = "AREA"

    def save(self, area: ParkingArea) -> None:
        """Insert or update the area, writing only the spaces that changed."""
        with self._db.transaction():
            self._db.execute(
                "INSERT INTO parking_areas (area_id, name) VALUES (?, ?) "
                "ON CONFLICT(area_id) DO UPDATE SET name = excluded.name",
                (area.area_id, area.name),
            )
            stored = {
                row["number"]: row["plate_number"]
                for row in self._db.execute(
                    "SELECT number, plate_number FROM parking_spaces WHERE area_id = ?",
                    (area.area_id,),
                )
            }
            current = {space.number: space.plate_number for space in area.spaces}
            for number in stored.keys() - current.keys():
                self._db.execute(
                    "DELETE FROM parking_spaces WHERE area_id = ? AND number = ?",
                    (area.area_id, number),
                )
            for number, plate in current.items():
                if number not in stored or stored[number] != plate:
                    self._db.execute(
                        "INSERT INTO parking_spaces (area_id, number, plate_number) "
                        "VALUES (?, ?, ?) ON CONFLICT(area_id, number) "
                        "DO UPDATE SET plate_number = excluded.plate_number",
                        (area.area_id, number, plate),
                    )

    def get(self, area_id: str) -> ParkingArea:
        areas = self._select("WHERE a.area_id = ?", area_id)
        if not areas:
            raise NotFoundError("That parking area does not exist.")
        return areas[0]

    def list_all(self) -> list[ParkingArea]:
        return self._select("")

    def _select(self, where: str, *parameters: str) -> list[ParkingArea]:
        rows = self._db.execute(
            "SELECT a.area_id, a.name, s.number, s.plate_number FROM parking_areas a "
            f"JOIN parking_spaces s USING (area_id) {where} ORDER BY a.rowid, s.number",
            parameters,
        )
        names: dict[str, str] = {}
        spaces: dict[str, list[ParkingSpace]] = {}
        for row in rows:
            names[row["area_id"]] = row["name"]
            spaces.setdefault(row["area_id"], []).append(
                ParkingSpace(row["number"], row["plate_number"])
            )
        return [ParkingArea(area_id, name, spaces[area_id]) for area_id, name in names.items()]


class SqliteViolationRepository(_SqliteRepository, ViolationRepository):
    _prefix = "VIO"

    def add(self, violation: Violation) -> None:
        self._db.execute(
            "INSERT INTO violations (violation_id, plate_number, reason, report_date, "
            "reporter_id) VALUES (?, ?, ?, ?, ?)",
            (
                violation.violation_id,
                violation.plate_number,
                violation.reason,
                _to_text(violation.report_date),
                violation.reporter_id,
            ),
        )
        self.update(violation)

    def update(self, violation: Violation) -> None:
        fine = violation.fine
        self._db.execute(
            "UPDATE violations SET dismissed = ?, fine_amount = ?, payment_date = ? "
            "WHERE violation_id = ?",
            (
                violation.status is ViolationStatus.DISMISSED,
                str(fine.amount) if fine else None,
                _to_text(fine.payment_date) if fine else None,
                violation.violation_id,
            ),
        )

    def get(self, violation_id: str) -> Violation:
        rows = self._db.execute("SELECT * FROM violations WHERE violation_id = ?", (violation_id,))
        if not rows:
            raise NotFoundError("That violation does not exist.")
        return self._load(rows[0])

    def list_all(self) -> list[Violation]:
        rows = self._db.execute("SELECT * FROM violations ORDER BY rowid DESC")
        return [self._load(row) for row in rows]

    @staticmethod
    def _load(row: sqlite3.Row) -> Violation:
        fine = None
        if row["fine_amount"] is not None:
            fine = Fine(Decimal(row["fine_amount"]), _to_date(row["payment_date"]))
        return Violation(
            row["violation_id"],
            row["plate_number"],
            row["reason"],
            date.fromisoformat(row["report_date"]),
            row["reporter_id"],
            bool(row["dismissed"]),
            fine,
        )


class SqliteAccessRecordRepository(_SqliteRepository, AccessRecordRepository):
    _prefix = "GATE"

    def add(self, record: AccessRecord) -> None:
        self._db.execute(
            "INSERT INTO access_records (record_id, timestamp, action, decision, plate_number, "
            "area_id, reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                record.record_id,
                record.timestamp.isoformat(timespec="seconds"),
                record.action.name,
                record.decision.name,
                record.plate_number,
                record.area_id,
                record.reason,
            ),
        )

    def has_entered(self, plate_number: str, day: date) -> bool:
        rows = self._db.execute(
            "SELECT 1 FROM access_records WHERE plate_number = ? AND action = ? AND decision = ? "
            "AND substr(timestamp, 1, 10) = ? LIMIT 1",
            (plate_number, EntryExitType.ENTRY.name, AccessDecision.ALLOW.name, _to_text(day)),
        )
        return bool(rows)

    def list_recent(self, limit: int) -> list[AccessRecord]:
        rows = self._db.execute(
            "SELECT * FROM access_records ORDER BY rowid DESC LIMIT ?", (limit,)
        )
        return [
            AccessRecord(
                row["record_id"],
                datetime.fromisoformat(row["timestamp"]),
                EntryExitType[row["action"]],
                AccessDecision[row["decision"]],
                row["plate_number"],
                row["area_id"],
                row["reason"],
            )
            for row in rows
        ]
