"""The log of every decision made at the gate."""

from dataclasses import dataclass
from datetime import datetime

from .enums import AccessDecision, EntryExitType


@dataclass(frozen=True)
class AccessRecord:
    """Immutable, because a past gate decision must never be edited."""

    record_id: str
    timestamp: datetime
    action: EntryExitType
    decision: AccessDecision
    plate_number: str
    area_id: str
    reason: str

    @property
    def allowed(self) -> bool:
        return self.decision is AccessDecision.ALLOW
