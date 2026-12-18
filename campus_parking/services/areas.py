"""Parking areas and free-space counts (FR6)."""

from ..models import Action, BusinessRuleError, ParkingArea, User
from ..repositories.interfaces import ParkingAreaRepository, UnitOfWork
from .base import authorise


class ParkingAreaService:
    def __init__(self, unit_of_work: UnitOfWork, areas: ParkingAreaRepository):
        self._unit_of_work = unit_of_work
        self._areas = areas

    def list_areas(self) -> list[ParkingArea]:
        """Open to everyone, because visitors need to see free spaces before they arrive."""
        return self._areas.list_all()

    def add(self, actor: User, name: str, capacity: int) -> ParkingArea:
        authorise(actor, Action.MANAGE_AREAS)
        with self._unit_of_work.transaction():
            area = ParkingArea.with_capacity(self._areas.next_id(), name, capacity)
            if any(a.name.casefold() == area.name.casefold() for a in self._areas.list_all()):
                raise BusinessRuleError(f"There is already an area called {area.name}.")
            self._areas.save(area)
        return area

    def change_capacity(self, actor: User, area_id: str, capacity: int) -> ParkingArea:
        authorise(actor, Action.MANAGE_AREAS)
        with self._unit_of_work.transaction():
            area = self._areas.get(area_id)
            area.resize(capacity)
            self._areas.save(area)
        return area
