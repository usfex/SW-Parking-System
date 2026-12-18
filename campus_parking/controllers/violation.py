"""Violation reports, reviews and fine input."""

from datetime import date

from ..models import Violation
from ..models.validation import parse_amount, parse_date
from ..services.violations import ViolationService
from .session import Session


class ViolationController:
    def __init__(self, violations: ViolationService, session: Session):
        self._violations = violations
        self._session = session

    def report(self, plate_number: str, reason: str, report_date: "str | date") -> Violation:
        day = parse_date(report_date, "violation date")
        return self._violations.report(self._session.user, plate_number, reason, day)

    def confirm(self, violation_id: str, fine_amount: str) -> Violation:
        amount = parse_amount(fine_amount)
        return self._violations.confirm(self._session.user, violation_id, amount)

    def dismiss(self, violation_id: str) -> Violation:
        return self._violations.dismiss(self._session.user, violation_id)

    def mark_paid(self, violation_id: str) -> Violation:
        return self._violations.mark_paid(self._session.user, violation_id)

    def list_all(self) -> list[Violation]:
        return self._violations.list_all(self._session.user)

    def my_reports(self) -> list[Violation]:
        return self._violations.reported_by(self._session.user)

    def against_me(self) -> list[Violation]:
        return self._violations.against(self._session.user)
