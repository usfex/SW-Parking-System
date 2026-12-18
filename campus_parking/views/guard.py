"""Pages for security guards."""

from collections.abc import Callable

from PySide6.QtCore import QDate
from PySide6.QtWidgets import QLabel

from ..application import Application
from ..models import AccessRecord
from . import theme
from .page import Page
from .rows import GATE_HEADERS, VIOLATION_HEADERS, gate_rows, violation_rows
from .widgets import Card, ChoiceBox, DataTable, button, date_edit, field, line_edit


class GatePage(Page):
    title = "Gate"
    subtitle = "Check each car before it enters, and record each car that leaves."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.plate = line_edit("ABC 1234", max_length=20)
        self.plate.returnPressed.connect(self.check_entry)
        self.area = ChoiceBox("Choose an area")
        card.add_row(
            field("Plate number", self.plate),
            field("Parking area", self.area),
            button("Check entry", self.check_entry, "primary"),
            button("Record exit", self.record_exit),
        )
        self.decision = QLabel()
        self.decision.setWordWrap(True)
        self.decision.setMinimumHeight(84)
        card.body.addWidget(self.decision)
        self.body.addWidget(card)

        log = Card("Recent gate activity")
        self.log = DataTable(GATE_HEADERS, "No vehicle has used the gate yet.")
        log.body.addWidget(self.log)
        self.body.addWidget(log, 1)

    def open(self) -> None:
        self._show_decision(None)
        super().open()

    def refresh(self) -> None:
        names = self.app.areas.names()
        self.area.set_choices(names.items())
        self.log.set_rows(gate_rows(self.app.gate.recent(), names))

    def check_entry(self) -> None:
        self._use_gate(self.app.gate.enter)

    def record_exit(self) -> None:
        self._use_gate(self.app.gate.leave)

    def _use_gate(self, operation: Callable[[str, str | None], AccessRecord]) -> None:
        self._show_decision(None)
        record = self.attempt(
            lambda: operation(self.plate.text(), self.area.currentData()), lambda _: ""
        )
        if record:
            self.banner.hide()  # The large decision panel already shows the result.
            self._show_decision(record)
            self.plate.clear()
            self.plate.setFocus()

    def _show_decision(self, record: AccessRecord | None) -> None:
        colour, text = theme.ASPHALT, "Waiting for a vehicle"
        if record:
            colour = theme.GOOD if record.allowed else theme.BAD
            result = f"{record.action.value} {record.decision.value.lower()}"
            text = f"{result}: {record.plate_number}. {record.reason}"
        self.decision.setText(text)
        self.decision.setStyleSheet(
            f"background: {colour}; color: white; border-radius: 6px; padding: 12px 18px;"
            "font-family: Bahnschrift, 'Segoe UI'; font-size: 22px; font-weight: 600;"
        )


class ReportViolationPage(Page):
    title = "Report a violation"
    subtitle = "The parking administrator reviews each report and decides on the fine."

    def __init__(self, app: Application):
        super().__init__(app)
        card = Card()
        self.plate = line_edit("ABC 1234", max_length=20)
        self.reason = line_edit("Parked across two spaces")
        self.reason.returnPressed.connect(self.report)
        self.date = date_edit()
        self.date.setMaximumDate(QDate.currentDate())
        card.add_row(
            field("Plate number", self.plate),
            field("Reason", self.reason),
            field("Date", self.date),
            button("Send report", self.report, "primary"),
        )
        self.body.addWidget(card)

        mine = Card("My reports")
        self.table = DataTable(VIOLATION_HEADERS, "You have not reported a violation yet.")
        mine.body.addWidget(self.table)
        self.body.addWidget(mine, 1)

    def refresh(self) -> None:
        self.table.set_rows(violation_rows(self.app.violations.my_reports()))

    def report(self) -> None:
        violation = self.attempt(
            lambda: self.app.violations.report(
                self.plate.text(), self.reason.text(), self.date.date().toPython()
            ),
            lambda v: f"Report {v.violation_id} for {v.plate_number} was sent.",
        )
        if violation:
            self.plate.clear()
            self.reason.clear()
