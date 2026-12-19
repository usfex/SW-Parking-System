"""Storage contracts. Services depend on these, not on SQLite."""

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from datetime import date

from ..models import AccessRecord, ParkingArea, Permit, User, Vehicle, Violation


class UnitOfWork(ABC):
    @abstractmethod
    def transaction(self) -> AbstractContextManager[None]:
        """Group reads and writes so that they all succeed or all fail."""


class UserRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def find_by_id(self, user_id: str) -> User | None: ...

    @abstractmethod
    def add(self, user: User) -> None: ...

    @abstractmethod
    def update(self, user: User) -> None: ...

    @abstractmethod
    def find_by_email(self, email: str) -> User | None: ...

    @abstractmethod
    def find_by_university_id(self, university_id: str) -> User | None: ...

    @abstractmethod
    def list_all(self) -> list[User]: ...


class VehicleRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, vehicle: Vehicle) -> None: ...

    @abstractmethod
    def get(self, vehicle_id: str) -> Vehicle: ...

    @abstractmethod
    def find_by_plate(self, plate_number: str) -> Vehicle | None: ...

    @abstractmethod
    def list_by_owner(self, owner_id: str) -> list[Vehicle]: ...

    @abstractmethod
    def list_all(self) -> list[Vehicle]: ...


class PermitRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, permit: Permit) -> None: ...

    @abstractmethod
    def update(self, permit: Permit) -> None: ...

    @abstractmethod
    def delete(self, permit_id: str) -> None: ...

    @abstractmethod
    def get(self, permit_id: str) -> Permit: ...

    @abstractmethod
    def list_by_plate(self, plate_number: str) -> list[Permit]: ...

    @abstractmethod
    def list_all(self) -> list[Permit]: ...


class ParkingAreaRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def save(self, area: ParkingArea) -> None: ...

    @abstractmethod
    def get(self, area_id: str) -> ParkingArea: ...

    @abstractmethod
    def list_all(self) -> list[ParkingArea]: ...


class ViolationRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, violation: Violation) -> None: ...

    @abstractmethod
    def update(self, violation: Violation) -> None: ...

    @abstractmethod
    def get(self, violation_id: str) -> Violation: ...

    @abstractmethod
    def list_all(self) -> list[Violation]: ...


class AccessRecordRepository(ABC):
    @abstractmethod
    def next_id(self) -> str: ...

    @abstractmethod
    def add(self, record: AccessRecord) -> None: ...

    @abstractmethod
    def list_recent(self, limit: int) -> list[AccessRecord]: ...

    @abstractmethod
    def has_entered(self, plate_number: str, day: date) -> bool: ...
