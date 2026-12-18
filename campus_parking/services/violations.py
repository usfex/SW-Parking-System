"""Violations and fines (FR10, FR11)."""

from datetime import date
from decimal import Decimal

from ..models import Action, User, ValidationError, Violation
from ..repositories.interfaces import UnitOfWork, VehicleRepository, ViolationRepository
from .base import Clock, authorise


class ViolationService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        violations: ViolationRepository,
        vehicles: VehicleRepository,
        clock: Clock,
    ):
        self._unit_of_work = unit_of_work
        self._violations = violations
        self._vehicles = vehicles
        self._clock = clock

    def report(self, actor: User, plate_number: str, reason: str, report_date: date) -> Violation:
        """The plate may be unknown, because unregistered cars also break rules."""
        authorise(actor, Action.REPORT_VIOLATION)
        if report_date > self._clock().date():
            raise ValidationError("The violation date cannot be in the future.")
        with self._unit_of_work.transaction():
            violation = actor.report_violation(
                self._violations.next_id(), plate_number, reason, report_date
            )
            self._violations.add(violation)
        return violation

    def confirm(self, actor: User, violation_id: str, fine_amount: Decimal) -> Violation:
        return self._review(actor, violation_id, fine_amount)

    def dismiss(self, actor: User, violation_id: str) -> Violation:
        return self._review(actor, violation_id, None)

    def mark_paid(self, actor: User, violation_id: str) -> Violation:
        authorise(actor, Action.MANAGE_FINES)
        with self._unit_of_work.transaction():
            violation = self._violations.get(violation_id)
            violation.mark_paid(self._clock().date())
            self._violations.update(violation)
        return violation

    def list_all(self, actor: User) -> list[Violation]:
        authorise(actor, Action.MANAGE_FINES)
        return self._violations.list_all()

    def reported_by(self, actor: User) -> list[Violation]:
        authorise(actor, Action.REPORT_VIOLATION)
        return [v for v in self._violations.list_all() if v.reporter_id == actor.user_id]

    def against(self, actor: User) -> list[Violation]:
        """Violations recorded for the user's own vehicles."""
        plates = {v.plate_number for v in self._vehicles.list_by_owner(actor.user_id)}
        return [v for v in self._violations.list_all() if v.plate_number in plates]

    def _review(self, actor: User, violation_id: str, fine_amount: Decimal | None) -> Violation:
        authorise(actor, Action.MANAGE_FINES)
        with self._unit_of_work.transaction():
            violation = self._violations.get(violation_id)
            actor.review_violation(violation, fine_amount)
            self._violations.update(violation)
        return violation
