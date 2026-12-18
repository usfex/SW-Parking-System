"""Pages for parking administrators."""

from PySide6.QtWidgets import QSpinBox, QTabWidget

from ..application import Application
from ..models import RegularPermit
from .page import Page
from .rows import (
    AREA_HEADERS,
    GATE_HEADERS,
    VIOLATION_HEADERS,
    area_rows,
    gate_rows,
    violation_rows,
)
from .widgets import Card, ChoiceBox, DataTable, button, date_edit, field, label, line_edit


class PermitRequestsPage(Page):
    title = "Permit requests"
    subtitle = "Select a request, then approve or reject it. Approved permits last one semester."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.table = DataTable(
            ("Permit", "Plate", "Applicant", "Parking area", "Requested", "Status"),
            "No requests are waiting.",
        )
        card.body.addWidget(self.table)
        card.add_row(
            label(""),
            button("Reject", self.reject, "danger"),
            button("Approve", self.approve, "primary"),
        )
        self.body.addWidget(card, 1)

    def refresh(self) -> None:
        areas = self.app.areas.names()
        people = self.app.records.overview().user_names
        self.table.set_rows(
            [
                (
                    p.permit_id,
                    (
                        p.permit_id,
                        p.plate_number,
                        people[p.applicant_id],
                        areas[p.area_id],
                        p.issue_date,
                        p.status,
                    ),
                )
                for p in self.app.permits.pending()
            ]
        )

    def approve(self) -> None:
        permit_id = self.selected(self.table, "a request")
        if permit_id:
            self.attempt(
                lambda: self.app.permits.approve(permit_id),
                lambda p: f"{p.permit_id} is approved and valid until {p.expiry_date}.",
            )

    def reject(self) -> None:
        permit_id = self.selected(self.table, "a request")
        if permit_id:
            self.attempt(
                lambda: self.app.permits.reject(permit_id),
                lambda p: f"{p.permit_id} is rejected.",
            )


class VisitorPermitsPage(Page):
    title = "Visitor permits"
    subtitle = "A visitor permit works for one day only: the expiry date you choose."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.plate = line_edit("VST 101", max_length=20)
        self.plate.returnPressed.connect(self.create_permit)
        self.area = ChoiceBox("Choose an area")
        self.expiry = date_edit()
        card.add_row(
            field("Plate number", self.plate),
            field("Parking area", self.area),
            field("Expiry date", self.expiry),
            button("Create permit", self.create_permit, "primary"),
        )
        self.body.addWidget(card)

        issued = Card("Issued visitor permits")
        self.table = DataTable(
            ("Permit", "Plate", "Parking area", "Created", "Expiry date", "Status"),
            "No visitor permits have been created.",
        )
        issued.body.addWidget(self.table)
        self.body.addWidget(issued, 1)

    def refresh(self) -> None:
        names = self.app.areas.names()
        today = self.app.clock().date()
        self.area.set_choices(names.items())
        self.table.set_rows(
            [
                (
                    p.permit_id,
                    (
                        p.permit_id,
                        p.plate_number,
                        names[p.area_id],
                        p.issue_date,
                        p.expiry_date,
                        p.status_on(today),
                    ),
                )
                for p in self.app.permits.visitor_permits()
            ]
        )

    def create_permit(self) -> None:
        permit = self.attempt(
            lambda: self.app.permits.create_visitor(
                self.plate.text(), self.area.currentData(), self.expiry.date().toPython()
            ),
            lambda p: f"{p.permit_id} is ready: {p.plate_number} can park on {p.expiry_date}.",
        )
        if permit:
            self.plate.clear()


class ViolationsPage(Page):
    title = "Violations and fines"
    subtitle = "Confirm a report with a fine, or dismiss it. Mark a fine paid once you receive it."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.table = DataTable(VIOLATION_HEADERS, "No violations have been reported.")
        card.body.addWidget(self.table)
        self.amount = line_edit("150", max_length=12)
        card.add_row(
            field("Fine for the selected violation (EGP)", self.amount),
            button("Dismiss", self.dismiss, "danger"),
            button("Mark paid", self.mark_paid),
            button("Confirm with fine", self.confirm_violation, "primary"),
        )
        self.body.addWidget(card, 1)

    def refresh(self) -> None:
        self.table.set_rows(violation_rows(self.app.violations.list_all()))

    def confirm_violation(self) -> None:
        violation_id = self.selected(self.table, "a violation")
        if violation_id and self.attempt(
            lambda: self.app.violations.confirm(violation_id, self.amount.text()),
            lambda v: f"{v.violation_id} is confirmed with a fine of {v.fine.amount} EGP.",
        ):
            self.amount.clear()

    def dismiss(self) -> None:
        violation_id = self.selected(self.table, "a violation")
        if violation_id:
            self.attempt(
                lambda: self.app.violations.dismiss(violation_id),
                lambda v: f"{v.violation_id} is dismissed. No fine was created.",
            )

    def mark_paid(self) -> None:
        violation_id = self.selected(self.table, "a violation")
        if violation_id:
            self.attempt(
                lambda: self.app.violations.mark_paid(violation_id),
                lambda v: f"The fine for {v.violation_id} is marked paid.",
            )


class AreasPage(Page):
    title = "Parking areas"
    subtitle = "Add areas and set how many spaces each one has."

    def __init__(self, app: Application):
        super().__init__(app)
        add = Card("Add an area")
        self.name = line_edit("Sports Centre", max_length=60)
        self.name.returnPressed.connect(self.add_area)
        self.capacity = self._capacity_input()
        add.add_row(
            field("Area name", self.name),
            field("Spaces", self.capacity),
            button("Add area", self.add_area, "primary"),
        )
        self.body.addWidget(add)

        change = Card("Change the number of spaces", "A space with a car in it is never removed.")
        self.area = ChoiceBox("Choose an area")
        self.new_capacity = self._capacity_input()
        change.add_row(
            field("Area", self.area),
            field("New number of spaces", self.new_capacity),
            button("Save", self.change_capacity, "primary"),
        )
        self.body.addWidget(change)

        listing = Card("All areas")
        self.table = DataTable(AREA_HEADERS, "No areas yet.")
        listing.body.addWidget(self.table)
        self.body.addWidget(listing, 1)

    @staticmethod
    def _capacity_input() -> QSpinBox:
        spin = QSpinBox()
        spin.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        spin.setRange(1, 500)
        spin.setValue(20)
        return spin

    def refresh(self) -> None:
        areas = self.app.areas.list_areas()
        self.area.set_choices((a.area_id, a.name) for a in areas)
        self.table.set_rows(area_rows(areas))

    def add_area(self) -> None:
        if self.attempt(
            lambda: self.app.areas.add(self.name.text(), self.capacity.value()),
            lambda a: f"{a.name} is open with {a.capacity} spaces.",
        ):
            self.name.clear()

    def change_capacity(self) -> None:
        self.attempt(
            lambda: self.app.areas.change_capacity(
                self.area.currentData(), self.new_capacity.value()
            ),
            lambda a: f"{a.name} now has {a.capacity} spaces.",
        )


class RecordsPage(Page):
    title = "Records"
    subtitle = "All permits, vehicles, violations, spaces and gate activity."

    def __init__(self, app: Application):
        super().__init__(app)
        self.summary = label("", "heading")
        self.body.addWidget(self.summary)
        self.search = line_edit("Search by plate, name, status or date")
        self.search.setAccessibleName("Search records")
        self.search.textChanged.connect(self._filter)
        self.body.addWidget(self.search)

        self.permits = DataTable(
            ("Permit", "Type", "Plate", "Applicant", "Parking area", "Valid until", "Status"),
            "No permits yet.",
        )
        self.vehicles = DataTable(("Vehicle", "Plate", "Owner", "Registered"), "No vehicles yet.")
        self.violations = DataTable(VIOLATION_HEADERS, "No violations yet.")
        self.spaces = DataTable(AREA_HEADERS, "No areas yet.")
        self.gate_log = DataTable(GATE_HEADERS, "No gate activity yet.")
        self._tabs = {
            "Permits": self.permits,
            "Vehicles": self.vehicles,
            "Violations": self.violations,
            "Spaces in use": self.spaces,
            "Gate log": self.gate_log,
        }
        tabs = QTabWidget()
        for name, table in self._tabs.items():
            card = Card()
            card.body.addWidget(table)
            if table is self.permits:
                card.add_row(label(""), button("Revoke permit", self.revoke, "danger"))
            tabs.addTab(card, name)
        self.body.addWidget(tabs, 1)

    def refresh(self) -> None:
        records = self.app.records.overview()
        today = self.app.clock().date()
        areas = {a.area_id: a.name for a in records.areas}
        people = records.user_names
        self.summary.setText(f"{records.spaces_in_use} of {records.total_spaces} spaces are in use")
        self.permits.set_rows(
            [
                (
                    p.permit_id,
                    (
                        p.permit_id,
                        p.kind,
                        p.plate_number,
                        people[p.applicant_id] if isinstance(p, RegularPermit) else None,
                        areas[p.area_id],
                        p.expiry_date,
                        p.status_on(today),
                    ),
                )
                for p in records.permits
            ]
        )
        self.vehicles.set_rows(
            [
                (
                    v.vehicle_id,
                    (v.vehicle_id, v.plate_number, people[v.owner_id], v.registration_date),
                )
                for v in records.vehicles
            ]
        )
        self.violations.set_rows(violation_rows(records.violations))
        self.spaces.set_rows(area_rows(records.areas))
        self.gate_log.set_rows(gate_rows(records.gate_log, areas))
        self._filter(self.search.text())

    def revoke(self) -> None:
        permit_id = self.selected(self.permits, "a permit")
        if permit_id and self.confirm(f"Revoke {permit_id}? This cannot be undone."):
            self.attempt(
                lambda: self.app.permits.revoke(permit_id),
                lambda p: f"{p.permit_id} is revoked.",
            )

    def _filter(self, text: str) -> None:
        for table in self._tabs.values():
            table.filter_rows(text)
