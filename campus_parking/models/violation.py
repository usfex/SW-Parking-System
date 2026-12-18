"""Violations and fines. Lifecycle: Reported -> Dismissed, or Confirmed -> Paid."""

from datetime import date
from decimal import Decimal

from .enums import ViolationStatus
from .errors import BusinessRuleError
from .validation import normalise_plate, parse_amount, require_text


class Fine:
    """The penalty for one confirmed violation."""

    def __init__(self, amount: Decimal, payment_date: date | None = None):
        self._amount = parse_amount(amount)
        self._payment_date = payment_date

    @property
    def amount(self) -> Decimal:
        return self._amount

    @property
    def payment_date(self) -> date | None:
        return self._payment_date

    @property
    def paid(self) -> bool:
        return self._payment_date is not None

    def mark_paid(self, on_date: date) -> None:
        if self.paid:
            raise BusinessRuleError("This fine is already paid.")
        self._payment_date = on_date


class Violation:
    def __init__(
        self,
        violation_id: str,
        plate_number: str,
        reason: str,
        report_date: date,
        reporter_id: str,
        dismissed: bool = False,
        fine: Fine | None = None,
    ):
        self._violation_id = violation_id
        self._plate_number = normalise_plate(plate_number)
        self._reason = require_text(reason, "reason for the violation", 200)
        self._report_date = report_date
        self._reporter_id = reporter_id
        self._dismissed = dismissed
        self._fine = fine

    @property
    def violation_id(self) -> str:
        return self._violation_id

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def reason(self) -> str:
        return self._reason

    @property
    def report_date(self) -> date:
        return self._report_date

    @property
    def reporter_id(self) -> str:
        return self._reporter_id

    @property
    def fine(self) -> Fine | None:
        return self._fine

    @property
    def status(self) -> ViolationStatus:
        if self._dismissed:
            return ViolationStatus.DISMISSED
        if self._fine is None:
            return ViolationStatus.REPORTED
        return ViolationStatus.PAID if self._fine.paid else ViolationStatus.CONFIRMED

    def confirm(self, amount: Decimal) -> Fine:
        self._require_undecided()
        self._fine = Fine(amount)
        return self._fine

    def dismiss(self) -> None:
        self._require_undecided()
        self._dismissed = True

    def mark_paid(self, on_date: date) -> None:
        if self._fine is None:
            raise BusinessRuleError("Only a confirmed violation has a fine to pay.")
        self._fine.mark_paid(on_date)

    def _require_undecided(self) -> None:
        if self.status is not ViolationStatus.REPORTED:
            raise BusinessRuleError("This violation has already been reviewed.")
