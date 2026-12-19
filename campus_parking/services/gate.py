"""Gate entry and exit (FR8, FR9)."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from ..models import AccessDecision, AccessRecord, Action, EntryExitType, ParkingArea, Permit, User
from ..models.validation import normalise_plate
from ..repositories.interfaces import (
    AccessRecordRepository,
    ParkingAreaRepository,
    PermitRepository,
    UnitOfWork,
)
from .base import Clock, authorise
from .entry_rules import DEFAULT_ENTRY_RULES, EntryRequest, EntryRule


class GateDevice(ABC):
    """The external gate. A real barrier driver would implement this class."""

    @abstractmethod
    def send(self, record: AccessRecord) -> None: ...


class SimulatedGate(GateDevice):
    """Stands in for the barrier hardware, which is out of scope."""

    def __init__(self) -> None:
        self.is_open = False

    def send(self, record: AccessRecord) -> None:
        self.is_open = record.allowed


class GateService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        areas: ParkingAreaRepository,
        permits: PermitRepository,
        records: AccessRecordRepository,
        gate: GateDevice,
        clock: Clock,
        rules: Sequence[EntryRule] = DEFAULT_ENTRY_RULES,
    ):
        self._unit_of_work = unit_of_work
        self._areas = areas
        self._permits = permits
        self._records = records
        self._gate = gate
        self._clock = clock
        self._rules = rules

    def enter(self, actor: User, plate_number: str, area_id: str) -> AccessRecord:
        """Allow or deny entry. An allowed vehicle takes one space."""
        authorise(actor, Action.OPERATE_GATE)
        plate = normalise_plate(plate_number)
        with self._unit_of_work.transaction():
            area = self._areas.get(area_id)
            refusal = self._first_refusal(
                EntryRequest(
                    plate,
                    area,
                    self._permits.list_by_plate(plate),
                    self._area_holding(plate),
                    self._clock().date(),
                )
            )
            if refusal:
                record = self._log(EntryExitType.ENTRY, plate, area, False, refusal)
            else:
                space = area.admit(plate)
                self._areas.save(area)
                message = f"Go to space {space.number}."
                for permit in self._use_up_permits(plate):
                    message += f" Guest permit {permit.permit_id} is used and deleted."
                record = self._log(EntryExitType.ENTRY, plate, area, True, message)
        self._gate.send(record)
        return record

    def leave(self, actor: User, plate_number: str, area_id: str) -> AccessRecord:
        """Record an exit. The permit is not checked: an expired permit must not trap a car."""
        authorise(actor, Action.OPERATE_GATE)
        plate = normalise_plate(plate_number)
        with self._unit_of_work.transaction():
            area = self._areas.get(area_id)
            if area.space_of(plate) is None:
                message = f"This vehicle is not inside {area.name}."
                record = self._log(EntryExitType.EXIT, plate, area, False, message)
            else:
                space = area.release(plate)
                self._areas.save(area)
                message = f"Space {space.number} is free again."
                record = self._log(EntryExitType.EXIT, plate, area, True, message)
        self._gate.send(record)
        return record

    def recent(self, actor: User, limit: int = 50) -> list[AccessRecord]:
        authorise(actor, Action.OPERATE_GATE)
        return self._records.list_recent(limit)

    def _first_refusal(self, request: EntryRequest) -> str | None:
        refusals = (rule.refusal(request) for rule in self._rules)
        return next((reason for reason in refusals if reason), None)

    def _use_up_permits(self, plate: str) -> list[Permit]:
        """Delete the one-time permits that this entry used."""
        today = self._clock().date()
        used = [
            p for p in self._permits.list_by_plate(plate) if p.single_use and p.is_active(today)
        ]
        for permit in used:
            self._permits.delete(permit.permit_id)
        return used

    def _area_holding(self, plate: str) -> ParkingArea | None:
        return next((a for a in self._areas.list_all() if a.space_of(plate)), None)

    def _log(
        self, action: EntryExitType, plate: str, area: ParkingArea, allowed: bool, reason: str
    ) -> AccessRecord:
        record = AccessRecord(
            self._records.next_id(),
            self._clock(),
            action,
            AccessDecision.ALLOW if allowed else AccessDecision.DENY,
            plate,
            area.area_id,
            reason,
        )
        self._records.add(record)
        return record
