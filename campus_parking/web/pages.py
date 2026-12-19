"""What each web page shows, and what its buttons do.

Every command returns a message. The server turns errors into messages the same way for all pages.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..application import Application
from ..models import AccessRecord, Action
from ..views.rows import (
    AREA_HEADERS,
    GATE_HEADERS,
    MY_PERMIT_HEADERS,
    PERMIT_HEADERS,
    REQUEST_HEADERS,
    VEHICLE_HEADERS,
    VIOLATION_HEADERS,
    VISITOR_HEADERS,
    area_rows,
    gate_rows,
    my_permit_rows,
    permit_rows,
    request_rows,
    vehicle_rows,
    violation_rows,
    visitor_rows,
)

Form = Mapping[str, str]


@dataclass(frozen=True)
class Message:
    text: str
    kind: str = "good"


@dataclass(frozen=True)
class WebPage:
    slug: str
    title: str
    subtitle: str
    action: Action | None  # What the user must be allowed to do, or None for every user.
    load: Callable[[Application], dict]
    commands: Mapping[str, Callable[[Application, Form], Message]] = field(default_factory=dict)


# Students and employees


def load_permits(app: Application) -> dict:
    areas = app.areas.names()
    return {
        "vehicles": {v.vehicle_id: v.plate_number for v in app.vehicles.my_vehicles()},
        "areas": areas,
        "headers": MY_PERMIT_HEADERS,
        "rows": my_permit_rows(app.permits.my_permits(), areas, app.clock().date()),
    }


def register_vehicle(app: Application, form: Form) -> Message:
    vehicle = app.vehicles.register(form.get("plate", ""))
    return Message(f"{vehicle.plate_number} is registered. You can now request a permit for it.")


def request_permit(app: Application, form: Form) -> Message:
    permit = app.permits.request(form.get("vehicle"), form.get("area"))
    return Message(f"Request {permit.permit_id} was sent. It is waiting for approval.")


def load_my_violations(app: Application) -> dict:
    return {"headers": VIOLATION_HEADERS, "rows": violation_rows(app.violations.against_me())}


# Security guards


def load_gate(app: Application) -> dict:
    areas = app.areas.names()
    return {
        "areas": areas,
        "headers": GATE_HEADERS,
        "rows": gate_rows(app.gate.recent(), areas),
    }


def _gate_message(record: AccessRecord) -> Message:
    result = f"{record.action.value} {record.decision.value.lower()}"
    kind = "allowed" if record.allowed else "denied"
    return Message(f"{result}: {record.plate_number}. {record.reason}", kind)


def check_entry(app: Application, form: Form) -> Message:
    return _gate_message(app.gate.enter(form.get("plate", ""), form.get("area")))


def record_exit(app: Application, form: Form) -> Message:
    return _gate_message(app.gate.leave(form.get("plate", ""), form.get("area")))


def load_reports(app: Application) -> dict:
    return {"headers": VIOLATION_HEADERS, "rows": violation_rows(app.violations.my_reports())}


def report_violation(app: Application, form: Form) -> Message:
    violation = app.violations.report(
        form.get("plate", ""), form.get("reason", ""), form.get("date", "")
    )
    return Message(f"Report {violation.violation_id} for {violation.plate_number} was sent.")


# Administrators


def load_requests(app: Application) -> dict:
    people = app.records.overview().user_names
    return {
        "headers": REQUEST_HEADERS,
        "rows": request_rows(app.permits.pending(), app.areas.names(), people),
    }


def approve(app: Application, form: Form) -> Message:
    permit = app.permits.approve(form.get("id", ""))
    return Message(f"{permit.permit_id} is approved and valid until {permit.expiry_date}.")


def reject(app: Application, form: Form) -> Message:
    return Message(f"{app.permits.reject(form.get('id', '')).permit_id} is rejected.")


def load_visitors(app: Application) -> dict:
    areas = app.areas.names()
    return {
        "areas": areas,
        "headers": VISITOR_HEADERS,
        "rows": visitor_rows(app.permits.visitor_permits(), areas, app.clock().date()),
    }


def create_visitor(app: Application, form: Form) -> Message:
    permit = app.permits.create_visitor(
        form.get("plate", ""), form.get("area"), form.get("expiry", "")
    )
    return Message(
        f"{permit.permit_id} is ready: {permit.plate_number} can park on {permit.expiry_date}."
    )


def load_fines(app: Application) -> dict:
    return {"headers": VIOLATION_HEADERS, "rows": violation_rows(app.violations.list_all())}


def confirm_violation(app: Application, form: Form) -> Message:
    violation = app.violations.confirm(form.get("id", ""), form.get("amount", ""))
    return Message(
        f"{violation.violation_id} is confirmed with a fine of {violation.fine.amount} EGP."
    )


def dismiss_violation(app: Application, form: Form) -> Message:
    violation = app.violations.dismiss(form.get("id", ""))
    return Message(f"{violation.violation_id} is dismissed. No fine was created.")


def mark_paid(app: Application, form: Form) -> Message:
    violation = app.violations.mark_paid(form.get("id", ""))
    return Message(f"The fine for {violation.violation_id} is marked paid.")


def load_areas(app: Application) -> dict:
    areas = app.areas.list_areas()
    return {"areas": app.areas.names(), "headers": AREA_HEADERS, "rows": area_rows(areas)}


def add_area(app: Application, form: Form) -> Message:
    area = app.areas.add(form.get("name", ""), form.get("capacity", ""))
    return Message(f"{area.name} is open with {area.capacity} spaces.")


def change_capacity(app: Application, form: Form) -> Message:
    area = app.areas.change_capacity(form.get("area"), form.get("new_capacity", ""))
    return Message(f"{area.name} now has {area.capacity} spaces.")


def load_records(app: Application) -> dict:
    records = app.records.overview()
    areas = {a.area_id: a.name for a in records.areas}
    people = records.user_names
    permits = permit_rows(records.permits, areas, people, app.clock().date())
    return {
        "records": records,
        "permits": {"headers": PERMIT_HEADERS, "rows": permits},
        "sections": {
            "Vehicles": {
                "headers": VEHICLE_HEADERS,
                "rows": vehicle_rows(records.vehicles, people),
            },
            "Violations": {
                "headers": VIOLATION_HEADERS,
                "rows": violation_rows(records.violations),
            },
            "Spaces in use": {"headers": AREA_HEADERS, "rows": area_rows(records.areas)},
            "Gate log": {"headers": GATE_HEADERS, "rows": gate_rows(records.gate_log, areas)},
        },
    }


def revoke(app: Application, form: Form) -> Message:
    return Message(f"{app.permits.revoke(form.get('id', '')).permit_id} is revoked.")


# Everyone


def load_spaces(app: Application) -> dict:
    user = app.session.user
    return {
        "parking": app.areas.list_areas(),
        "show_plates": user.can(Action.OPERATE_GATE) or user.can(Action.VIEW_RECORDS),
    }


def save_name(app: Application, form: Form) -> Message:
    app.accounts.update_name(form.get("name", ""))
    return Message("Your name is saved.")


def change_password(app: Application, form: Form) -> Message:
    app.accounts.change_password(
        form.get("current", ""), form.get("new", ""), form.get("repeated", "")
    )
    return Message("Your password is changed.")


PAGES: tuple[WebPage, ...] = (
    WebPage(
        "permits",
        "Vehicles and permits",
        "Register your car, then request a permit for the area where you want to park.",
        Action.REQUEST_PERMIT,
        load_permits,
        {"register": register_vehicle, "request": request_permit},
    ),
    WebPage(
        "my-violations",
        "My violations",
        "Violations recorded for your vehicles. Pay fines at the parking office.",
        Action.REGISTER_VEHICLE,
        load_my_violations,
    ),
    WebPage(
        "gate",
        "Gate",
        "Check each car before it enters, and record each car that leaves.",
        Action.OPERATE_GATE,
        load_gate,
        {"enter": check_entry, "leave": record_exit},
    ),
    WebPage(
        "report",
        "Report a violation",
        "The parking administrator reviews each report and decides on the fine.",
        Action.REPORT_VIOLATION,
        load_reports,
        {"send": report_violation},
    ),
    WebPage(
        "requests",
        "Permit requests",
        "Approve or reject each request. Approved permits last one semester.",
        Action.DECIDE_PERMIT,
        load_requests,
        {"approve": approve, "reject": reject},
    ),
    WebPage(
        "visitors",
        "Visitor permits",
        "A visitor permit works for one day only: the expiry date you choose.",
        Action.CREATE_VISITOR_PERMIT,
        load_visitors,
        {"create": create_visitor},
    ),
    WebPage(
        "fines",
        "Violations and fines",
        "Confirm a report with a fine, or dismiss it. Mark a fine paid once you receive it.",
        Action.MANAGE_FINES,
        load_fines,
        {"confirm": confirm_violation, "dismiss": dismiss_violation, "paid": mark_paid},
    ),
    WebPage(
        "areas",
        "Parking areas",
        "Add areas and set how many spaces each one has.",
        Action.MANAGE_AREAS,
        load_areas,
        {"add": add_area, "resize": change_capacity},
    ),
    WebPage(
        "records",
        "Records",
        "All permits, vehicles, violations, spaces and gate activity.",
        Action.VIEW_RECORDS,
        load_records,
        {"revoke": revoke},
    ),
    WebPage(
        "spaces",
        "Free spaces",
        "A green light means the space is free. A red light and a car mean it is taken.",
        None,
        load_spaces,
    ),
    WebPage(
        "account",
        "My account",
        "Change your name or password.",
        None,
        lambda app: {},
        {"name": save_name, "password": change_password},
    ),
)
