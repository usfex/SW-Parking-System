"""The administrator's records overview."""

from ..services.records import ParkingRecords, RecordsService
from .session import Session


class RecordsController:
    def __init__(self, records: RecordsService, session: Session):
        self._records = records
        self._session = session

    def overview(self) -> ParkingRecords:
        return self._records.overview(self._session.user)
