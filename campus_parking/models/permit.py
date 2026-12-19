"""Permits. Lifecycle: Pending -> Active or Rejected; Active -> Expired or Revoked."""

from abc import ABC, abstractmethod
from datetime import date

from .enums import PermitStatus
from .errors import BusinessRuleError
from .semester import Semester
from .validation import normalise_plate


class Permit(ABC):
    """Permission for one plate number to use one parking area."""

    def __init__(
        self,
        permit_id: str,
        plate_number: str,
        area_id: str,
        issue_date: date,
        expiry_date: date | None,
        status: PermitStatus,
    ):
        self._permit_id = permit_id
        self._plate_number = normalise_plate(plate_number)
        self._area_id = area_id
        self._issue_date = issue_date
        self._expiry_date = expiry_date
        self._status = status

    @property
    def permit_id(self) -> str:
        return self._permit_id

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def area_id(self) -> str:
        return self._area_id

    @property
    def issue_date(self) -> date:
        return self._issue_date

    @property
    def expiry_date(self) -> date | None:
        return self._expiry_date

    @property
    def status(self) -> PermitStatus:
        """The last recorded status. See status_on for expiry."""
        return self._status

    @property
    @abstractmethod
    def kind(self) -> str:
        """The permit type shown to users."""

    @property
    def single_use(self) -> bool:
        """True when the gate deletes the permit after one entry."""
        return False

    def status_on(self, day: date) -> PermitStatus:
        """The status on a given day. Expiry follows from the date, so it is never stale."""
        if (
            self._status is PermitStatus.ACTIVE
            and self._expiry_date is not None
            and day > self._expiry_date
        ):
            return PermitStatus.EXPIRED
        return self._status

    def is_active(self, on_date: date) -> bool:
        return self.status_on(on_date) is PermitStatus.ACTIVE

    def inactive_reason(self, on_date: date) -> str:
        """Explain to the guard why this permit does not open the gate."""
        status = self.status_on(on_date)
        if status is PermitStatus.EXPIRED:
            return f"The permit expired on {self._expiry_date}."
        if status is PermitStatus.PENDING:
            return "The permit request has not been approved yet."
        return f"The permit is {status.value.lower()}."

    def valid_for(self, area_id: str) -> bool:
        return self._area_id == area_id

    def revoke(self, on_date: date) -> None:
        if self.status_on(on_date) is not PermitStatus.ACTIVE:
            raise BusinessRuleError("Only an active permit can be revoked.")
        self._status = PermitStatus.REVOKED


class RegularPermit(Permit):
    """A semester permit for a registered vehicle. An administrator must approve it."""

    def __init__(
        self,
        permit_id: str,
        plate_number: str,
        area_id: str,
        issue_date: date,
        applicant_id: str,
        expiry_date: date | None = None,
        status: PermitStatus = PermitStatus.PENDING,
        semester: str = "",
        decision_date: date | None = None,
    ):
        super().__init__(permit_id, plate_number, area_id, issue_date, expiry_date, status)
        self._applicant_id = applicant_id
        self._semester = semester
        self._decision_date = decision_date

    @property
    def kind(self) -> str:
        return "Regular"

    @property
    def applicant_id(self) -> str:
        return self._applicant_id

    @property
    def semester(self) -> str:
        return self._semester

    @property
    def decision_date(self) -> date | None:
        return self._decision_date

    def approve(self, on_date: date, semester: Semester) -> None:
        self._require_pending()
        self._status = PermitStatus.ACTIVE
        self._decision_date = on_date
        self._semester = semester.name
        self._expiry_date = semester.end

    def deny(self, on_date: date) -> None:
        self._require_pending()
        self._status = PermitStatus.REJECTED
        self._decision_date = on_date

    def _require_pending(self) -> None:
        if self._status is not PermitStatus.PENDING:
            raise BusinessRuleError("This request has already been decided.")


class VisitorPermit(Permit):
    """A permit that works on one calendar day only: its expiry date."""

    def __init__(
        self,
        permit_id: str,
        plate_number: str,
        area_id: str,
        issue_date: date,
        expiry_date: date,
        status: PermitStatus = PermitStatus.ACTIVE,
    ):
        super().__init__(permit_id, plate_number, area_id, issue_date, expiry_date, status)

    @property
    def kind(self) -> str:
        return "Visitor"

    def is_active(self, on_date: date) -> bool:
        return super().is_active(on_date) and on_date == self.expiry_date

    def inactive_reason(self, on_date: date) -> str:
        if self.status_on(on_date) is PermitStatus.ACTIVE:
            return f"The {self.kind.lower()} permit is only valid on {self.expiry_date}."
        return super().inactive_reason(on_date)


class GuestPermit(VisitorPermit):
    """A visitor permit that a guest creates without an account. It works for one entry."""

    @property
    def kind(self) -> str:
        return "Guest"

    @property
    def single_use(self) -> bool:
        return True
