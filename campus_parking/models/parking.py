"""Parking areas and the individual spaces they are made of."""

from collections.abc import Iterable

from .enums import AreaState, LEDStatus
from .errors import BusinessRuleError
from .validation import parse_capacity, require_text


class ParkingSpace:
    """One bay. Its LED always follows its occupancy, so the two cannot disagree."""

    def __init__(self, number: int, plate_number: str | None = None):
        self._number = number
        self._plate_number = plate_number

    @property
    def number(self) -> int:
        return self._number

    @property
    def plate_number(self) -> str | None:
        return self._plate_number

    @property
    def occupied(self) -> bool:
        return self._plate_number is not None

    @property
    def led_status(self) -> LEDStatus:
        return LEDStatus.RED if self.occupied else LEDStatus.GREEN

    def occupy(self, plate_number: str) -> None:
        if self.occupied:
            raise BusinessRuleError(f"Space {self._number} is already taken.")
        self._plate_number = plate_number

    def release(self) -> None:
        self._plate_number = None


class ParkingArea:
    """A group of spaces. Counts come from the spaces, so 0 <= occupied <= capacity."""

    def __init__(self, area_id: str, name: str, spaces: Iterable[ParkingSpace]):
        self._area_id = area_id
        self._name = require_text(name, "area name", 60)
        self._spaces = sorted(spaces, key=lambda space: space.number)

    @classmethod
    def with_capacity(cls, area_id: str, name: str, capacity: int) -> "ParkingArea":
        count = parse_capacity(capacity)
        return cls(area_id, name, [ParkingSpace(n) for n in range(1, count + 1)])

    @property
    def area_id(self) -> str:
        return self._area_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def spaces(self) -> tuple[ParkingSpace, ...]:
        return tuple(self._spaces)

    @property
    def capacity(self) -> int:
        return len(self._spaces)

    @property
    def occupied_spaces(self) -> int:
        return sum(space.occupied for space in self._spaces)

    @property
    def available_spaces(self) -> int:
        return self.capacity - self.occupied_spaces

    @property
    def state(self) -> AreaState:
        if self.available_spaces == 0:
            return AreaState.FULL
        return AreaState.AVAILABLE if self.occupied_spaces else AreaState.EMPTY

    def space_of(self, plate_number: str) -> ParkingSpace | None:
        return next((s for s in self._spaces if s.plate_number == plate_number), None)

    def admit(self, plate_number: str) -> ParkingSpace:
        """Give the vehicle the first free space. Occupancy goes up by one."""
        space = next((s for s in self._spaces if not s.occupied), None)
        if space is None:
            raise BusinessRuleError(f"{self._name} is full.")
        space.occupy(plate_number)
        return space

    def release(self, plate_number: str) -> ParkingSpace:
        """Free the vehicle's space. Occupancy goes down by one."""
        space = self.space_of(plate_number)
        if space is None:
            raise BusinessRuleError(f"{plate_number} is not parked in {self._name}.")
        space.release()
        return space

    def resize(self, capacity: int) -> None:
        """Add or remove spaces. A space with a car in it is never removed."""
        target = parse_capacity(capacity)
        if target < self.occupied_spaces:
            raise BusinessRuleError(
                f"{self._name} has {self.occupied_spaces} cars inside, "
                f"so its capacity cannot be {target}."
            )
        while self.capacity > target:
            self._spaces.remove(next(s for s in reversed(self._spaces) if not s.occupied))
        used = {space.number for space in self._spaces}
        number = 1
        while self.capacity < target:
            if number not in used:
                self._spaces.append(ParkingSpace(number))
            number += 1
        self._spaces.sort(key=lambda space: space.number)
