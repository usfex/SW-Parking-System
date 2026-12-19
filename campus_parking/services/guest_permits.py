"""One-time guest permits. Anyone can create one, so there is no user to authorise."""

from ..models import BusinessRuleError, GuestPermit, ParkingArea, PermitStatus
from ..models.validation import normalise_plate
from ..repositories.interfaces import (
    AccessRecordRepository,
    ParkingAreaRepository,
    PermitRepository,
    UnitOfWork,
)
from .base import Clock


class GuestPermitService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        permits: PermitRepository,
        areas: ParkingAreaRepository,
        records: AccessRecordRepository,
        clock: Clock,
    ):
        self._unit_of_work = unit_of_work
        self._permits = permits
        self._areas = areas
        self._records = records
        self._clock = clock

    def create(self, plate_number: str, area_id: str) -> GuestPermit:
        """Create a permit for today. The gate deletes it when the car enters."""
        plate = normalise_plate(plate_number)
        today = self._clock().date()
        with self._unit_of_work.transaction():
            area = self._areas.get(area_id)
            self._check_vehicle(plate)
            if not self._spaces_left(area):
                raise BusinessRuleError(
                    f"{area.name} has no free space for guests now. Choose another area."
                )
            permit = GuestPermit(self._permits.next_id(), plate, area.area_id, today, today)
            self._permits.add(permit)
        return permit

    def open_areas(self) -> list[tuple[ParkingArea, int]]:
        """Areas that can take another guest, with the number of spaces left for guests."""
        counted = [(area, self._spaces_left(area)) for area in self._areas.list_all()]
        return [(area, spaces) for area, spaces in counted if spaces]

    def _check_vehicle(self, plate: str) -> None:
        """Allow one permit for each plate, and one guest visit a day."""
        today = self._clock().date()
        if any(area.space_of(plate) for area in self._areas.list_all()):
            raise BusinessRuleError(f"{plate} is already inside the parking.")
        for permit in self._permits.list_by_plate(plate):
            if permit.status_on(today) in (PermitStatus.ACTIVE, PermitStatus.PENDING):
                raise BusinessRuleError(f"{plate} already has a permit. Only one is allowed.")
            if permit.status is PermitStatus.REVOKED and permit.expiry_date >= today:
                raise BusinessRuleError(
                    f"The permit for {plate} was revoked. Ask the parking administrator."
                )
        if self._records.has_entered(plate, today):
            raise BusinessRuleError(f"{plate} has already used the parking today.")

    def _spaces_left(self, area: ParkingArea) -> int:
        """Free spaces, less the guests who have a permit for today but have not arrived."""
        today = self._clock().date()
        expected = sum(
            permit.single_use and permit.is_active(today) and permit.valid_for(area.area_id)
            for permit in self._permits.list_all()
        )
        return max(0, area.available_spaces - expected)
