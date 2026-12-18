"""Pages for students and university employees."""

from ..application import Application
from .page import Page
from .rows import VIOLATION_HEADERS, violation_rows
from .widgets import Card, ChoiceBox, DataTable, button, field, line_edit


class VehiclesAndPermitsPage(Page):
    """Registration and permit request on one page, so a new user finishes in two steps."""

    title = "Vehicles and permits"
    subtitle = "Register your car, then request a permit for the area where you want to park."

    def __init__(self, app: Application):
        super().__init__(app)
        register = Card("1. Register a vehicle", "You can register up to two vehicles.")
        self.plate = line_edit("ABC 1234", max_length=20)
        self.plate.returnPressed.connect(self.register_vehicle)
        register.add_row(
            field("Plate number", self.plate),
            button("Register vehicle", self.register_vehicle, "primary"),
        )
        self.body.addWidget(register)

        request = Card(
            "2. Request a permit",
            "The parking office reviews each request. An approved permit lasts until the end of "
            "the semester.",
        )
        self.vehicle = ChoiceBox("Choose a vehicle")
        self.area = ChoiceBox("Choose an area")
        request.add_row(
            field("Vehicle", self.vehicle),
            field("Parking area", self.area),
            button("Request permit", self.request_permit, "primary"),
        )
        self.body.addWidget(request)

        permits = Card("My permits")
        self.permits = DataTable(
            ("Permit", "Plate", "Parking area", "Requested", "Status", "Valid until"),
            "You have not requested a permit yet.",
        )
        permits.body.addWidget(self.permits)
        self.body.addWidget(permits, 1)

    def refresh(self) -> None:
        names = self.app.areas.names()
        today = self.app.clock().date()
        vehicles = self.app.vehicles.my_vehicles()
        self.vehicle.set_choices((v.vehicle_id, v.plate_number) for v in vehicles)
        self.area.set_choices(names.items())
        self.permits.set_rows(
            [
                (
                    p.permit_id,
                    (
                        p.permit_id,
                        p.plate_number,
                        names[p.area_id],
                        p.issue_date,
                        p.status_on(today),
                        p.expiry_date,
                    ),
                )
                for p in self.app.permits.my_permits()
            ]
        )

    def register_vehicle(self) -> None:
        vehicle = self.attempt(
            lambda: self.app.vehicles.register(self.plate.text()),
            lambda v: f"{v.plate_number} is registered. You can now request a permit for it.",
        )
        if vehicle:
            self.plate.clear()
            self.vehicle.setCurrentIndex(self.vehicle.findData(vehicle.vehicle_id))

    def request_permit(self) -> None:
        self.attempt(
            lambda: self.app.permits.request(self.vehicle.currentData(), self.area.currentData()),
            lambda p: f"Request {p.permit_id} was sent. It is waiting for approval.",
        )


class MyViolationsPage(Page):
    title = "My violations"
    subtitle = "Violations recorded for your vehicles. Pay fines at the parking office."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.table = DataTable(VIOLATION_HEADERS, "No violations are recorded for your vehicles.")
        card.body.addWidget(self.table)
        self.body.addWidget(card, 1)

    def refresh(self) -> None:
        self.table.set_rows(violation_rows(self.app.violations.against_me()))
