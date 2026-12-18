"""Gate entry and exit input."""

from ..models import AccessRecord, ValidationError
from ..services.gate import GateService
from .session import Session


class GateController:
    def __init__(self, gate: GateService, session: Session):
        self._gate = gate
        self._session = session

    def enter(self, plate_number: str, area_id: str | None) -> AccessRecord:
        return self._gate.enter(self._session.user, plate_number, self._chosen(area_id))

    def leave(self, plate_number: str, area_id: str | None) -> AccessRecord:
        return self._gate.leave(self._session.user, plate_number, self._chosen(area_id))

    def recent(self) -> list[AccessRecord]:
        return self._gate.recent(self._session.user)

    @staticmethod
    def _chosen(area_id: str | None) -> str:
        if not area_id:
            raise ValidationError("Choose a parking area.")
        return area_id
