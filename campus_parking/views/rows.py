"""Turns records into table rows for the desktop pages and the website. Needs no Qt."""

from collections.abc import Iterable, Mapping
from datetime import date

from ..models import AccessRecord, ParkingArea, Permit, RegularPermit, Vehicle, Violation

Row = tuple[str, tuple[object, ...]]

VIOLATION_HEADERS = ("Violation", "Plate", "Reason", "Date", "Status", "Fine (EGP)")
GATE_HEADERS = ("Time", "Plate", "Parking area", "Direction", "Decision", "Details")
MY_PERMIT_HEADERS = ("Permit", "Plate", "Parking area", "Requested", "Status", "Valid until")
REQUEST_HEADERS = ("Permit", "Plate", "Applicant", "Parking area", "Requested", "Status")
VISITOR_HEADERS = ("Permit", "Plate", "Parking area", "Created", "Expiry date", "Status")
PERMIT_HEADERS = (
    "Permit",
    "Type",
    "Plate",
    "Applicant",
    "Parking area",
    "Valid until",
    "Status",
)
VEHICLE_HEADERS = ("Vehicle", "Plate", "Owner", "Registered")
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


def my_permit_rows(
    permits: Iterable[Permit], area_names: Mapping[str, str], today: date
) -> list[Row]:
    return [
        (
            p.permit_id,
            (
                p.permit_id,
                p.plate_number,
                area_names[p.area_id],
                p.issue_date,
                p.status_on(today),
                p.expiry_date,
            ),
        )
        for p in permits
    ]


def request_rows(
    permits: Iterable[RegularPermit], area_names: Mapping[str, str], people: Mapping[str, str]
) -> list[Row]:
    return [
        (
            p.permit_id,
            (
                p.permit_id,
                p.plate_number,
                people[p.applicant_id],
                area_names[p.area_id],
                p.issue_date,
                p.status,
            ),
        )
        for p in permits
    ]


def visitor_rows(
    permits: Iterable[Permit], area_names: Mapping[str, str], today: date
) -> list[Row]:
    return [
        (
            p.permit_id,
            (
                p.permit_id,
                p.plate_number,
                area_names[p.area_id],
                p.issue_date,
                p.expiry_date,
                p.status_on(today),
            ),
        )
        for p in permits
    ]


def permit_rows(
    permits: Iterable[Permit],
    area_names: Mapping[str, str],
    people: Mapping[str, str],
    today: date,
) -> list[Row]:
    return [
        (
            p.permit_id,
            (
                p.permit_id,
                p.kind,
                p.plate_number,
                people[p.applicant_id] if isinstance(p, RegularPermit) else None,
                area_names[p.area_id],
                p.expiry_date,
                p.status_on(today),
            ),
        )
        for p in permits
    ]


def vehicle_rows(vehicles: Iterable[Vehicle], people: Mapping[str, str]) -> list[Row]:
    return [
        (v.vehicle_id, (v.vehicle_id, v.plate_number, people[v.owner_id], v.registration_date))
        for v in vehicles
    ]
