# Smart Campus Parking & Permit Management System

A website for campus parking: accounts, vehicles, digital permits, live free spaces, gate checks,
violations and fines. It works on computers and phones. This is the Phase 3 code of the Software
Engineering course project. It implements FR1 to FR12 from Phase 1 and the design from Phase 2.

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

## Open the website

1. Download [**SmartCampusParking.exe**](https://github.com/RarorPro/SW-Parking-System/releases/latest/download/SmartCampusParking.exe).
2. Double-click it.

The website opens in Chrome, or in your default browser if Chrome is not installed. Nothing needs to
be installed. It takes a few seconds to start.

A small black window opens too. **Keep it open while you use the website, and close it to stop.**

The program is not code-signed, so Windows may show a SmartScreen warning. Choose **More info**, then
**Run anyway**.

### On a phone

Connect the phone to the same Wi-Fi as the computer. Open a terminal in
the folder with the program and run `.\SmartCampusParking.exe --network`. Then open `http://YOUR-PC-ADDRESS:8000` on the
phone. To find the address, run `ipconfig` and look for **IPv4 Address**. If Windows Firewall asks,
allow access on private networks. Use this only on a network you trust, because the connection is not
encrypted.

### On the internet

The steps above run the website on your own computer. To give it a public address, log in to
[Render](https://dashboard.render.com) with GitHub, choose **New**, then **Blueprint**, and select this
repository. Render reads its settings from `render.yaml`. On the free plan, saved data goes back to the
sample data when the site sleeps or restarts.

## Demo accounts

The first start adds sample data and four demo accounts. The login screen has a link for each one. The password for all of them is `Parking123`.

| Role | Email | Can do |
| --- | --- | --- |
| Student | `student@campus.example` | Register vehicles, request permits, see own violations |
| University employee | `employee@campus.example` | Same as a student |
| Parking administrator | `admin@campus.example` | Decide permits, create visitor permits, set fines, manage areas, see all records |
| Security guard | `guard@campus.example` | Check entry, record exits, report violations |

Free spaces are visible on the login screen without an account, so visitors can check them too.

## Guest permits

A guest does not need an account. On the login page, choose **Guest? Get a permit for today**, enter the
plate number and pick an area. If the area has a free space, the guest gets a permit number. The permit
works for one entry, today only. When the guard lets the car in, the permit is deleted. Each plate can
have only one permit, and one guest visit a day.

## Where data is saved

Everything is in one SQLite file: `%LOCALAPPDATA%\SmartCampusParking\parking.db`. To start
again with fresh sample data, close the website and delete that file.

| Option | Effect |
| --- | --- |
| `--database PATH` | Use another database file |
| `--no-demo` | Do not add sample data. This also leaves out the administrator and guard accounts |
| `--port NUMBER` | Use this port. Without it, the first free port from 8000 to 8009 is used |
| `--network` | Let other devices on the network connect |
| `--no-browser` | Do not open a browser |

## Run from source

Needs Python 3.11 or newer.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m campus_parking.web
```

`run_website.bat` does all of this with a double-click.

The same system also has an optional desktop window, built with Qt. It uses the same controllers and
data. Start it with `python -m campus_parking`.

| Task | Command |
| --- | --- |
| Run all tests | `pytest` |
| Run only the acceptance tests | `pytest tests/test_acceptance.py -v` |
| Check code style | `ruff check .` |
| Test, then build the `.exe` | `build.bat` |

Pushing a version tag, such as `v1.0.0`, builds the `.exe` on GitHub and publishes it as a release.

## Project layout

```
campus_parking/
  models/         Entities and the rules they protect (the M in MVC)
  web/            The website: pages, styles and server (the V)
  views/          Optional desktop window (a second V on the same controllers)
  controllers/    Connect the views to the services and hold the login session (the C)
  services/       Business operations and role checks
  repositories/   Storage interfaces and their SQLite versions
  application.py  Creates the objects and connects them
tests/            Acceptance, unit, website and desktop tests
packaging/        Recipe for the .exe
wsgi.py           Entry point for web hosts
render.yaml       Settings for hosting on Render
```
