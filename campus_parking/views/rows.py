"""Turns records into table rows, for tables that appear on more than one page."""

from collections.abc import Iterable

from ..models import AccessRecord, ParkingArea, Violation

Row = tuple[str, tuple[object, ...]]

VIOLATION_HEADERS = ("Violation", "Plate", "Reason", "Date", "Status", "Fine (EGP)")
GATE_HEADERS = ("Time", "Plate", "Parking area", "Direction", "Decision", "Details")
AREA_HEADERS = ("Area", "Spaces", "Taken", "Free", "State")


def violation_rows(violations: Iterable[Violation]) -> list[Row]:
    return [
        (
            v.violation_id,
            (
                v.violation_id,
                v.plate_number,
                v.reason,
                v.report_date,
                v.status,
                v.fine.amount if v.fine else None,
            ),
        )
        for v in violations
    ]


def gate_rows(records: Iterable[AccessRecord], area_names: dict[str, str]) -> list[Row]:
    return [
        (
            r.record_id,
            (
                f"{r.timestamp:%Y-%m-%d %H:%M}",
                r.plate_number,
                area_names[r.area_id],
                r.action.value,
                r.decision.value,
                r.reason,
            ),
        )
        for r in records
    ]


def area_rows(areas: Iterable[ParkingArea]) -> list[Row]:
    return [
        (a.area_id, (a.name, a.capacity, a.occupied_spaces, a.available_spaces, a.state.value))
        for a in areas
    ]
