"""Guest permit input. Guests have no account, so no session is needed."""

from ..models import GuestPermit, ParkingArea, ValidationError
from ..services.guest_permits import GuestPermitService


class GuestController:
    def __init__(self, guests: GuestPermitService):
        self._guests = guests

    def create_permit(self, plate_number: str, area_id: str | None) -> GuestPermit:
        if not area_id:
            raise ValidationError("Choose a parking area.")
        return self._guests.create(plate_number, area_id)

    def open_areas(self) -> list[tuple[ParkingArea, int]]:
        return self._guests.open_areas()
