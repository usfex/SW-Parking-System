"""SQLite connection, schema and transactions."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ..models import StorageError
from .interfaces import UnitOfWork

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sequences (
    prefix TEXT PRIMARY KEY,
    value  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    user_id       TEXT PRIMARY KEY,
    role          TEXT NOT NULL,
    name          TEXT NOT NULL,
    university_id TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id        TEXT PRIMARY KEY,
    owner_id          TEXT NOT NULL REFERENCES users(user_id),
    plate_number      TEXT NOT NULL UNIQUE,
    registration_date TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS parking_areas (
    area_id TEXT PRIMARY KEY,
    name    TEXT NOT NULL UNIQUE COLLATE NOCASE
);
CREATE TABLE IF NOT EXISTS parking_spaces (
    area_id      TEXT NOT NULL REFERENCES parking_areas(area_id),
    number       INTEGER NOT NULL,
    plate_number TEXT UNIQUE,
    PRIMARY KEY (area_id, number)
);
CREATE TABLE IF NOT EXISTS permits (
    permit_id     TEXT PRIMARY KEY,
    kind          TEXT NOT NULL CHECK (kind IN ('Regular', 'Visitor')),
    plate_number  TEXT NOT NULL,
    area_id       TEXT NOT NULL REFERENCES parking_areas(area_id),
    issue_date    TEXT NOT NULL,
    expiry_date   TEXT,
    status        TEXT NOT NULL,
    applicant_id  TEXT REFERENCES users(user_id),
    semester      TEXT NOT NULL DEFAULT '',
    decision_date TEXT,
    single_use    INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS permits_by_plate ON permits(plate_number);
CREATE TABLE IF NOT EXISTS violations (
    violation_id TEXT PRIMARY KEY,
    plate_number TEXT NOT NULL,
    reason       TEXT NOT NULL,
    report_date  TEXT NOT NULL,
    reporter_id  TEXT NOT NULL REFERENCES users(user_id),
    dismissed    INTEGER NOT NULL DEFAULT 0,
    fine_amount  TEXT,
    payment_date TEXT
);
CREATE TABLE IF NOT EXISTS access_records (
    record_id    TEXT PRIMARY KEY,
    timestamp    TEXT NOT NULL,
    action       TEXT NOT NULL,
    decision     TEXT NOT NULL,
    plate_number TEXT NOT NULL,
    area_id      TEXT NOT NULL REFERENCES parking_areas(area_id),
    reason       TEXT NOT NULL
);
"""


class Database(UnitOfWork):
    """One SQLite connection. Several app windows may safely share the same file."""

    def __init__(self, path: "str | Path"):
        self._depth = 0
        self._connection = None
        try:
            if str(path) != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(path, timeout=10, isolation_level=None)
            self._connection.row_factory = sqlite3.Row
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.executescript(_SCHEMA)
            self._upgrade()
        except (sqlite3.Error, OSError) as error:
            if self._connection:
                self._connection.close()
            raise StorageError(f"The database could not be opened: {error}") from error

    def _upgrade(self) -> None:
        """Add what files from older versions lack. Their records stay as they are."""
        if self._has_single_use():
            return
        with self.transaction():
            if not self._has_single_use():  # Another window may have just added it.
                self.execute("ALTER TABLE permits ADD COLUMN single_use INTEGER NOT NULL DEFAULT 0")

    def _has_single_use(self) -> bool:
        columns = self.execute("PRAGMA table_info(permits)")
        return any(column["name"] == "single_use" for column in columns)

    def execute(self, sql: str, parameters: tuple = ()) -> list[sqlite3.Row]:
        try:
            return self._connection.execute(sql, parameters).fetchall()
        except sqlite3.Error as error:
            raise StorageError(f"The saved data could not be used: {error}") from error

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Take the write lock first, so a rule checked here still holds when we save.

        Nested calls join the outer transaction.
        """
        if self._depth == 0:
            self.execute("BEGIN IMMEDIATE")
        self._depth += 1
        try:
            yield
            if self._depth == 1:
                self.execute("COMMIT")
        except BaseException:
            if self._depth == 1 and self._connection.in_transaction:
                self.execute("ROLLBACK")
            raise
        finally:
            self._depth -= 1

    def next_id(self, prefix: str) -> str:
        """Return the next readable ID, such as PRM-0007."""
        row = self.execute(
            "INSERT INTO sequences VALUES (?, 1) "
            "ON CONFLICT(prefix) DO UPDATE SET value = value + 1 RETURNING value",
            (prefix,),
        )[0]
        return f"{prefix}-{row['value']:04}"

    def close(self) -> None:
        self._connection.close()
