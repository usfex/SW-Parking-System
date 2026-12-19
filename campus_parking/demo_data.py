"""Sample data for the first start. It goes through the controllers, so every rule applies."""

from .application import Application
from .models import UserRole

DEMO_PASSWORD = "Parking123"
DEMO_ACCOUNTS = (
    (UserRole.STUDENT, "Sara Adel", "20250001", "student@campus.example"),
    (UserRole.EMPLOYEE, "Omar Fathy", "EMP1001", "employee@campus.example"),
    (UserRole.ADMIN, "Nadia Samir", "ADM0001", "admin@campus.example"),
    (UserRole.GUARD, "Karim Nabil", "GRD0001", "guard@campus.example"),
)
_AREAS = (("Main Gate", 24), ("Engineering Building", 18), ("Library", 12))
_VISITORS = (("VST101", 0), ("VST102", 0), ("VST103", 0), ("VST104", 1), ("VST105", 2))


def load_demo_data(app: Application) -> None:
    today = app.clock().date()
    # Hashing is slow on purpose, and this password is public, so one hash serves all four.
    password_hash = app.account_service.hash_password(DEMO_PASSWORD)
    with app.database.transaction():
        student, employee, admin, guard = (
            app.account_service.add(role, name, university_id, email, password_hash)
            for role, name, university_id, email in DEMO_ACCOUNTS
        )

        app.session.start(admin)
        areas = [app.areas.add(name, capacity) for name, capacity in _AREAS]
        for plate, index in _VISITORS:
            app.permits.create_visitor(plate, areas[index].area_id, today)

        app.session.start(student)
        car = app.vehicles.register("ABC 1234")
        student_permit = app.permits.request(car.vehicle_id, areas[0].area_id)

        app.session.start(employee)
        car = app.vehicles.register("EMP 5678")
        app.permits.request(car.vehicle_id, areas[1].area_id)

        app.session.start(admin)
        app.permits.approve(student_permit.permit_id)

        app.session.start(guard)
        for plate, index in _VISITORS:
            app.gate.enter(plate, areas[index].area_id)
        app.violations.report("ABC 1234", "Parked across two spaces", today)
        app.violations.report("XYZ 999", "Parked without a permit", today)
        app.session.end()


def has_demo_accounts(app: Application) -> bool:
    return app.account_service.is_registered(DEMO_ACCOUNTS[0][3])
