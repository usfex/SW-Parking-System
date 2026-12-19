# Smart Campus Parking & Permit Management System

Campus parking in one system: accounts, vehicles, digital permits, live free spaces, gate checks,
violations and fines. It comes as a **Windows application** and as a **website** for computers and
phones. It is Phase 3 of the Software Engineering course project and implements FR1 to FR12 from
Phase 1 and the design from Phase 2.

![Free spaces with one LED per space](docs/images/free-spaces.png)

## Team

Cairo University, Faculty of Computers and Artificial Intelligence, 2026/2027. Submitted to
Dr. Lamia Abo Zaid.

| Name | Student ID |
| --- | --- |
| Yousuf Ismail Mohamed | 20257026 |
| Youssef Tamer Hassan Mahmoud | 20256051 |
| Marwan Ehab Ibrahim | 20257004 |
| Youssef Ahmed Gbr | 20255002 |
| Hamza Mohamed Barakat | 20257033 |

## Open the Windows application

1. Download [`release/SmartCampusParking.zip`](release/SmartCampusParking.zip).
2. Right-click it and choose **Extract All**.
3. Open the `SmartCampusParking` folder and double-click `SmartCampusParking.exe`. Keep it in this
   folder, because it needs the files next to it.

Nothing needs to be installed. It opens in about 1 second. The very first start takes a few seconds
longer, while Windows checks the new files.

The application is not code-signed, so Windows may show a SmartScreen warning. Choose **More info**,
then **Run anyway**.

## Open the website

Needs Python 3.11 or newer. Double-click `run_website.bat`. The first time, it downloads what it
needs, then your browser opens http://127.0.0.1:8000.

To open it on a phone, connect the phone to the same Wi-Fi and run `run_website.bat --network`. Then
open `http://YOUR-PC-ADDRESS:8000` on the phone. To find the address, run `ipconfig` and look for
**IPv4 Address**. If Windows Firewall asks, allow access on private networks. Use this only on a
network you trust, because the connection is not encrypted.

To put it on the internet, see [Publish the website](docs/PUBLISH.md).

<img src="docs/images/website-phone.png" alt="The website on a phone" width="260">

## Demo accounts

The first start adds sample data and four demo accounts. The login screen has a link for each one. The password for all of them is `Parking123`.

| Role | Email | Can do |
| --- | --- | --- |
| Student | `student@campus.example` | Register vehicles, request permits, see own violations |
| University employee | `employee@campus.example` | Same as a student |
| Parking administrator | `admin@campus.example` | Decide permits, create visitor permits, set fines, manage areas, see all records |
| Security guard | `guard@campus.example` | Check entry, record exits, report violations |

Free spaces are visible on the login screen without an account, so visitors can check them too.

## Where data is saved

Everything is in one SQLite file: `%LOCALAPPDATA%\SmartCampusParking\parking.db`. The application and
the website use the same file, so a change in one appears in the other. To start again with fresh
sample data, close both and delete that file.

| Option | Effect |
| --- | --- |
| `--database PATH` | Use another database file |
| `--no-demo` | Do not add sample data. This also leaves out the administrator and guard accounts |
| `--port NUMBER` | Website only: use another port |

## Run from source

Needs Python 3.11 or newer.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m campus_parking          (the Windows application)
python -m campus_parking.web      (the website)
```

| Task | Command |
| --- | --- |
| Run all tests | `pytest` |
| Run only the acceptance tests | `pytest tests/test_acceptance.py -v` |
| Check code style | `ruff check .` |
| Test, then build the application | `build.bat` |

## Project layout

```
campus_parking/
  models/         Entities and the rules they protect (the M in MVC)
  views/          Windows application pages (the V)
  web/            Website pages (a second V on the same controllers)
  controllers/    Connect the views to the services and hold the login session (the C)
  services/       Business operations and role checks
  repositories/   Storage interfaces and their SQLite versions
  application.py  Creates the objects and connects them
tests/            Acceptance, unit, UI and website tests
docs/             Refined design, test plan and publishing guide
packaging/        Recipe for the Windows application
release/          The built application
wsgi.py           Entry point for web hosts
```

## Documents

- [Refined design](docs/DESIGN.md): MVC, class diagram, SOLID, and what changed since Phase 2
- [Test plan](docs/TEST_PLAN.md): Section 10 acceptance tests and the manual test script
- [Publish the website](docs/PUBLISH.md): free hosting on PythonAnywhere
