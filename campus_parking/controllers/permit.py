"""Permit requests, decisions and visitor permit input."""

from datetime import date

from ..models import Permit, RegularPermit, ValidationError, VisitorPermit
from ..models.validation import parse_date
from ..services.permits import PermitService
from .session import Session


class PermitController:
    def __init__(self, permits: PermitService, session: Session):
        self._permits = permits
        self._session = session

    def request(self, vehicle_id: str | None, area_id: str | None) -> RegularPermit:
        if not vehicle_id:
            raise ValidationError("Register a vehicle first, then choose it here.")
        if not area_id:
            raise ValidationError("Choose a parking area.")
        return self._permits.request_regular(self._session.user, vehicle_id, area_id)

    def approve(self, permit_id: str) -> RegularPermit:
        return self._permits.decide(self._session.user, permit_id, approved=True)

    def reject(self, permit_id: str) -> RegularPermit:
        return self._permits.decide(self._session.user, permit_id, approved=False)

    def revoke(self, permit_id: str) -> Permit:
        return self._permits.revoke(self._session.user, permit_id)

    def create_visitor(
        self, plate_number: str, area_id: str | None, expiry_date: "str | date"
    ) -> VisitorPermit:
        if not area_id:
            raise ValidationError("Choose a parking area.")
        day = parse_date(expiry_date, "expiry date")
        return self._permits.create_visitor(self._session.user, plate_number, area_id, day)

    def pending(self) -> list[RegularPermit]:
        return self._permits.pending(self._session.user)

    def visitor_permits(self) -> list[Permit]:
        return self._permits.visitor_permits(self._session.user)

    def my_permits(self) -> list[RegularPermit]:
        return self._permits.requested_by(self._session.user)
