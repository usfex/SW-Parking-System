"""Regular and visitor permits (FR4, FR5, FR7)."""

from datetime import date, timedelta

from ..models import (
    Action,
    BusinessRuleError,
    Permit,
    PermitStatus,
    RegularPermit,
    SemesterCalendar,
    User,
    ValidationError,
    VisitorPermit,
)
from ..models.validation import normalise_plate
from ..repositories.interfaces import (
    ParkingAreaRepository,
    PermitRepository,
    UnitOfWork,
    VehicleRepository,
)
from .base import Clock, authorise

VISITOR_BOOKING_DAYS = 30


class PermitService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        permits: PermitRepository,
        vehicles: VehicleRepository,
        areas: ParkingAreaRepository,
        calendar: SemesterCalendar,
        clock: Clock,
    ):
        self._unit_of_work = unit_of_work
        self._permits = permits
        self._vehicles = vehicles
        self._areas = areas
        self._calendar = calendar
        self._clock = clock

    def request_regular(self, actor: User, vehicle_id: str, area_id: str) -> RegularPermit:
        authorise(actor, Action.REQUEST_PERMIT)
        today = self._clock().date()
        with self._unit_of_work.transaction():
            vehicle = self._vehicles.get(vehicle_id)
            area = self._areas.get(area_id)
            permit = actor.request_regular_permit(
                self._permits.next_id(), vehicle, area.area_id, today
            )
            for existing in self._regular_permits(vehicle.plate_number):
                status = existing.status_on(today)
                if status in (PermitStatus.PENDING, PermitStatus.ACTIVE):
                    raise BusinessRuleError(
                        f"{vehicle.plate_number} already has a regular permit "
                        f"({existing.permit_id}, {status.value.lower()})."
                    )
            self._permits.add(permit)
        return permit

    def decide(self, actor: User, permit_id: str, approved: bool) -> RegularPermit:
        authorise(actor, Action.DECIDE_PERMIT)
        with self._unit_of_work.transaction():
            permit = self._permits.get(permit_id)
            if not isinstance(permit, RegularPermit):
                raise BusinessRuleError("Visitor permits do not need a decision.")
            actor.decide_permit(permit, approved, self._clock().date(), self._calendar)
            self._permits.update(permit)
        return permit

    def revoke(self, actor: User, permit_id: str) -> Permit:
        authorise(actor, Action.DECIDE_PERMIT)
        with self._unit_of_work.transaction():
            permit = self._permits.get(permit_id)
            permit.revoke(self._clock().date())
            self._permits.update(permit)
        return permit

    def create_visitor(
        self, actor: User, plate_number: str, area_id: str, expiry_date: date
    ) -> VisitorPermit:
        authorise(actor, Action.CREATE_VISITOR_PERMIT)
        plate = normalise_plate(plate_number)
        today = self._clock().date()
        if expiry_date < today:
            raise ValidationError("The expiry date cannot be in the past.")
        if expiry_date > today + timedelta(days=VISITOR_BOOKING_DAYS):
            raise ValidationError(
                f"Visitor permits can be created up to {VISITOR_BOOKING_DAYS} days ahead."
            )
        with self._unit_of_work.transaction():
            area = self._areas.get(area_id)
            if any(p.is_active(expiry_date) for p in self._permits.list_by_plate(plate)):
                raise BusinessRuleError(f"{plate} already has an active permit for {expiry_date}.")
            permit = actor.create_visitor_permit(
                self._permits.next_id(), plate, area.area_id, today, expiry_date
            )
            self._permits.add(permit)
        return permit

    def pending(self, actor: User) -> list[RegularPermit]:
        """Requests waiting for a decision, oldest first."""
        authorise(actor, Action.DECIDE_PERMIT)
        waiting = [p for p in self._permits.list_all() if p.status is PermitStatus.PENDING]
        return waiting[::-1]

    def visitor_permits(self, actor: User) -> list[Permit]:
        authorise(actor, Action.CREATE_VISITOR_PERMIT)
        """Permits an administrator issued. Guest permits appear in the records instead."""
        permits = self._permits.list_all()
        return [p for p in permits if isinstance(p, VisitorPermit) and not p.single_use]

    def requested_by(self, actor: User) -> list[RegularPermit]:
        authorise(actor, Action.REQUEST_PERMIT)
        return [
            p
            for p in self._permits.list_all()
            if isinstance(p, RegularPermit) and p.applicant_id == actor.user_id
        ]

    def _regular_permits(self, plate_number: str) -> list[RegularPermit]:
        permits = self._permits.list_by_plate(plate_number)
        return [p for p in permits if isinstance(p, RegularPermit)]
