"""Composition root: the only place that chooses concrete classes and connects them."""

from datetime import datetime
from pathlib import Path

from .controllers import (
    AccountController,
    AreaController,
    GateController,
    GuestController,
    PermitController,
    RecordsController,
    Session,
    VehicleController,
    ViolationController,
)
from .models import SemesterCalendar
from .repositories.database import Database
from .repositories.sqlite import (
    SqliteAccessRecordRepository,
    SqliteParkingAreaRepository,
    SqlitePermitRepository,
    SqliteUserRepository,
    SqliteVehicleRepository,
    SqliteViolationRepository,
)
from .services.accounts import AccountService
from .services.areas import ParkingAreaService
from .services.base import Clock
from .services.gate import GateDevice, GateService, SimulatedGate
from .services.guest_permits import GuestPermitService
from .services.permits import PermitService
from .services.records import RecordsService
from .services.security import PasswordHasher, Pbkdf2Hasher
from .services.vehicles import VehicleService
from .services.violations import ViolationService


class Application:
    """The controllers, ready to use. The views need nothing else."""

    def __init__(
        self,
        database_path: "str | Path",
        clock: Clock = datetime.now,
        hasher: PasswordHasher | None = None,
        gate: GateDevice | None = None,
    ):
        self.clock = clock
        self.database = database = Database(database_path)
        self.session = session = Session()

        self._users = users = SqliteUserRepository(database)
        vehicles = SqliteVehicleRepository(database)
        permits = SqlitePermitRepository(database)
        areas = SqliteParkingAreaRepository(database)
        violations = SqliteViolationRepository(database)
        gate_log = SqliteAccessRecordRepository(database)

        self.account_service = AccountService(database, users, hasher or Pbkdf2Hasher())
        vehicle_service = VehicleService(database, vehicles, clock)
        permit_service = PermitService(
            database, permits, vehicles, areas, SemesterCalendar(), clock
        )
        gate_service = GateService(
            database, areas, permits, gate_log, gate or SimulatedGate(), clock
        )
        violation_service = ViolationService(database, violations, vehicles, clock)
        records_service = RecordsService(users, vehicles, permits, areas, violations, gate_log)

        self.accounts = AccountController(self.account_service, session)
        self.vehicles = VehicleController(vehicle_service, session)
        self.permits = PermitController(permit_service, session)
        self.guests = GuestController(GuestPermitService(database, permits, areas, gate_log, clock))
        self.areas = AreaController(ParkingAreaService(database, areas), session)
        self.gate = GateController(gate_service, session)
        self.violations = ViolationController(violation_service, session)
        self.records = RecordsController(records_service, session)

    @property
    def is_new(self) -> bool:
        """True until the first account exists."""
        return not self._users.list_all()

    def close(self) -> None:
        self.database.close()
