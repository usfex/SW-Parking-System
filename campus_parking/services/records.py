"""The administrator's overview of everything in the system (FR12)."""

from dataclasses import dataclass

from ..models import AccessRecord, Action, ParkingArea, Permit, User, Vehicle, Violation
from ..repositories.interfaces import (
    AccessRecordRepository,
    ParkingAreaRepository,
    PermitRepository,
    UserRepository,
    VehicleRepository,
    ViolationRepository,
)
from .base import authorise

GATE_LOG_LIMIT = 500


@dataclass(frozen=True)
class ParkingRecords:
    permits: list[Permit]
    vehicles: list[Vehicle]
    violations: list[Violation]
    areas: list[ParkingArea]
    gate_log: list[AccessRecord]
    user_names: dict[str, str]

    @property
    def spaces_in_use(self) -> int:
        return sum(area.occupied_spaces for area in self.areas)

    @property
    def total_spaces(self) -> int:
        return sum(area.capacity for area in self.areas)


class RecordsService:
    def __init__(
        self,
        users: UserRepository,
        vehicles: VehicleRepository,
        permits: PermitRepository,
        areas: ParkingAreaRepository,
        violations: ViolationRepository,
        gate_log: AccessRecordRepository,
    ):
        self._users = users
        self._vehicles = vehicles
        self._permits = permits
        self._areas = areas
        self._violations = violations
        self._gate_log = gate_log

    def overview(self, actor: User) -> ParkingRecords:
        authorise(actor, Action.VIEW_RECORDS)
        return ParkingRecords(
            self._permits.list_all(),
            self._vehicles.list_all(),
            self._violations.list_all(),
            self._areas.list_all(),
            self._gate_log.list_recent(GATE_LOG_LIMIT),
            {user.user_id: user.name for user in self._users.list_all()},
        )
