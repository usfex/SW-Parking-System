"""Vehicle registration (FR3)."""

from ..models import Action, BusinessRuleError, User, Vehicle
from ..models.validation import normalise_plate
from ..repositories.interfaces import UnitOfWork, VehicleRepository
from .base import Clock, authorise


class VehicleService:
    def __init__(self, unit_of_work: UnitOfWork, vehicles: VehicleRepository, clock: Clock):
        self._unit_of_work = unit_of_work
        self._vehicles = vehicles
        self._clock = clock

    def register(self, actor: User, plate_number: str) -> Vehicle:
        authorise(actor, Action.REGISTER_VEHICLE)
        plate = normalise_plate(plate_number)
        with self._unit_of_work.transaction():
            owned = len(self._vehicles.list_by_owner(actor.user_id))
            vehicle = actor.register_vehicle(
                self._vehicles.next_id(), plate, self._clock().date(), owned
            )
            if self._vehicles.find_by_plate(plate):
                raise BusinessRuleError(f"{plate} is already registered.")
            self._vehicles.add(vehicle)
        return vehicle

    def owned_by(self, actor: User) -> list[Vehicle]:
        return self._vehicles.list_by_owner(actor.user_id)
