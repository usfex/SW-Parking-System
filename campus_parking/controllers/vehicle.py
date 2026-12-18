"""Vehicle registration input."""

from ..models import Vehicle
from ..services.vehicles import VehicleService
from .session import Session


class VehicleController:
    def __init__(self, vehicles: VehicleService, session: Session):
        self._vehicles = vehicles
        self._session = session

    def register(self, plate_number: str) -> Vehicle:
        return self._vehicles.register(self._session.user, plate_number)

    def my_vehicles(self) -> list[Vehicle]:
        return self._vehicles.owned_by(self._session.user)
