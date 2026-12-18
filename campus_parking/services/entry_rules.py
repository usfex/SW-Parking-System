"""The checks a vehicle must pass to enter. Add a rule here without touching the gate service."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from ..models import ParkingArea, Permit


@dataclass(frozen=True)
class EntryRequest:
    """Everything the rules need to know about one vehicle at the gate."""

    plate_number: str
    area: ParkingArea
    permits: list[Permit]
    parked_in: ParkingArea | None
    on_date: date

    @property
    def active_permits(self) -> list[Permit]:
        return [p for p in self.permits if p.is_active(self.on_date)]


class EntryRule(ABC):
    @abstractmethod
    def refusal(self, request: EntryRequest) -> str | None:
        """Return why entry is refused, or None when the rule is satisfied."""


class NotAlreadyParkedRule(EntryRule):
    def refusal(self, request: EntryRequest) -> str | None:
        if request.parked_in:
            return f"This vehicle is already inside {request.parked_in.name}."
        return None


class ActivePermitRule(EntryRule):
    def refusal(self, request: EntryRequest) -> str | None:
        if request.active_permits:
            return None
        if request.permits:
            return request.permits[0].inactive_reason(request.on_date)
        return "No permit was found for this vehicle."


class PermittedAreaRule(EntryRule):
    def refusal(self, request: EntryRequest) -> str | None:
        if any(p.valid_for(request.area.area_id) for p in request.active_permits):
            return None
        return f"The permit is not valid for {request.area.name}."


class FreeSpaceRule(EntryRule):
    def refusal(self, request: EntryRequest) -> str | None:
        return None if request.area.available_spaces else f"{request.area.name} is full."


DEFAULT_ENTRY_RULES: tuple[EntryRule, ...] = (
    NotAlreadyParkedRule(),
    ActivePermitRule(),
    PermittedAreaRule(),
    FreeSpaceRule(),
)
