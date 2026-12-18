# Smart Campus Parking & Permit Management System

A Windows desktop application for campus parking: accounts, vehicles, digital permits, live free
spaces, gate checks, violations and fines. It is Phase 3 of the Software Engineering course project
and implements FR1 to FR12 from Phase 1 and the design from Phase 2.

![Free spaces with one LED per space](docs/images/free-spaces.png)

## Open the application

Download [`release/SmartCampusParking.exe`](release/SmartCampusParking.exe) and double-click it.
Nothing needs to be installed. The first start takes about 10 seconds.

The file is not code-signed, so Windows may show a SmartScreen warning. Choose **More info**, then
**Run anyway**.

On the first start, the application adds sample data and four demo accounts. The login screen has a
link for each one. The password for all of them is `Parking123`.

| Role | Email | Can do |
| --- | --- | --- |
| Student | `student@campus.example` | Register vehicles, request permits, see own violations |
| University employee | `employee@campus.example` | Same as a student |
| Parking administrator | `admin@campus.example` | Decide permits, create visitor permits, set fines, manage areas, see all records |
| Security guard | `guard@campus.example` | Check entry, record exits, report violations |

Free spaces are visible on the login screen without an account, so visitors can check them too.

## Where data is saved

Everything is in one SQLite file: `%LOCALAPPDATA%\SmartCampusParking\parking.db`. To start again
with fresh sample data, close the application and delete that file.

| Option | Effect |
| --- | --- |
| `--database PATH` | Use another database file |
| `--no-demo` | Do not add sample data. This also leaves out the administrator and guard accounts |

## Run from source

Needs Python 3.11 or newer.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m campus_parking
```

| Task | Command |
| --- | --- |
| Run all tests | `pytest` |
| Run only the acceptance tests | `pytest tests/test_acceptance.py -v` |
| Check code style | `ruff check .` |
| Test, then build the `.exe` | `build.bat` |

## Project layout

```
campus_parking/
  models/         Entities and the rules they protect (the M in MVC)
  views/          Qt windows and pages (the V)
  controllers/    Connect the views to the services and hold the login session (the C)
  services/       Business operations and role checks
  repositories/   Storage interfaces and their SQLite versions
  application.py  Creates the objects and connects them
tests/            Acceptance, unit and UI tests
docs/             Refined design and test plan
packaging/        Recipe for the .exe
release/          The built application
```

## Documents

- [Refined design](docs/DESIGN.md): MVC, class diagram, SOLID, and what changed since Phase 2
- [Test plan](docs/TEST_PLAN.md): Section 10 acceptance tests and the manual test script
