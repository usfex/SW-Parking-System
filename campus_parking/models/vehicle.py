"""A car registered by a student or an employee."""

from datetime import date

from .validation import normalise_plate


class Vehicle:
    def __init__(self, vehicle_id: str, owner_id: str, plate_number: str, registration_date: date):
        self._vehicle_id = vehicle_id
        self._owner_id = owner_id
        self._plate_number = normalise_plate(plate_number)
        self._registration_date = registration_date

    @property
    def vehicle_id(self) -> str:
        return self._vehicle_id

    @property
    def owner_id(self) -> str:
        return self._owner_id

    @property
    def plate_number(self) -> str:
        return self._plate_number

    @property
    def registration_date(self) -> date:
        return self._registration_date
