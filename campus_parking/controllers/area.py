"""Parking area input and free-space queries."""

from ..models import ParkingArea, ValidationError
from ..models.validation import parse_capacity
from ..services.areas import ParkingAreaService
from .session import Session


class AreaController:
    def __init__(self, areas: ParkingAreaService, session: Session):
        self._areas = areas
        self._session = session

    def list_areas(self) -> list[ParkingArea]:
        return self._areas.list_areas()

    def names(self) -> dict[str, str]:
        return {area.area_id: area.name for area in self.list_areas()}

    def add(self, name: str, capacity: "str | int") -> ParkingArea:
        return self._areas.add(self._session.user, name, parse_capacity(capacity))

    def change_capacity(self, area_id: str | None, capacity: "str | int") -> ParkingArea:
        if not area_id:
            raise ValidationError("Choose a parking area.")
        return self._areas.change_capacity(self._session.user, area_id, parse_capacity(capacity))
