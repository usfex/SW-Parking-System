# Test plan

## 1. Acceptance tests (Section 10)

Every functional requirement has at least one acceptance test. All except AT-17 and AT-18 are
automated. The class or function name contains the test ID, for example `TestAT08GateDecision` in
`tests/test_acceptance.py`. AT-16 is in `tests/test_models.py` and AT-19
is in `tests/test_guest_permits.py`.

| Test ID | Requirement | Objective | Inputs and preconditions | Expected output |
| --- | --- | --- | --- | --- |
| AT-01 | FR1 | Create an account | Name, university ID, email and password. Repeat with a used email, a used ID and missing fields | The account is saved and can log in. Duplicates and missing fields are rejected |
| AT-02 | FR2 | Log in | A registered account. Try the correct password, a wrong password and an unknown email | The correct details open the user's pages. The others are denied with an error |
| AT-03 | FR3 | Register a vehicle | A logged-in student. Use a new plate, a registered plate and a third vehicle | The new plate is saved. The duplicate and the third vehicle are rejected |
| AT-04 | FR4 | Request a regular permit | A student or employee with a registered vehicle | The request is saved as Pending. A second request for the same vehicle is rejected |
| AT-05 | FR5 | Approve or reject a request | A pending request, and an administrator | Approved: Active until the semester ends. Rejected: Rejected. Other roles are denied |
| AT-06 | FR6 | Show free spaces | An area with 3 spaces and 1 car inside, then a full area | Shows 2 free, then 0 free |
| AT-07 | FR7 | Create a visitor permit | An administrator, a plate and an expiry date. Repeat with missing, invalid and past values | The permit works on that date only. Bad values are rejected |
| AT-08 | FR8 | Decide on entry | Plates with a valid, missing, pending, expired, revoked or wrong-area permit, and a full area | Only the valid permit with a free space is allowed. Each refusal gives a reason |
| AT-09 | FR9 | Update occupancy | One entry, one exit, an exit from an empty area and a repeated entry | +1 on entry and -1 on exit. Never below 0 or above capacity |
| AT-10 | FR10 | Report a violation | A guard, a plate, a reason and a date. Repeat with missing fields | The report is saved as Reported. Incomplete reports are rejected |
| AT-11 | FR11 | Confirm a violation and manage the fine | A reported violation, an administrator and an amount of 150.50 | Confirmed and unpaid, then Paid. A dismissed report has no fine. Guards are denied |
| AT-12 | FR12 | View all records | A permit, a vehicle, a violation and 1 of 2 spaces in use | The administrator sees them all. Other roles are denied |
| AT-13 | NFR1 | Load free spaces quickly | 50 users at once, 5 requests each | 95% of requests finish within 3 seconds |
| AT-14 | NFR2 | Protect passwords | Four saved accounts | The password text does not appear in the database file |
| AT-15 | NFR5 | Keep data | Save records, close the website, start it again | Permits, vehicles, violations and parked cars are still there |
| AT-16 | UC09 | Show the space LED | One free space, one car | Green when free, red when taken, green after the car leaves |
| AT-17 | NFR3 | Stay stable (manual) | Use the website for 1 hour | It does not stop unexpectedly |
| AT-18 | NFR4 | Easy for a new user (manual) | A person who has not used the website before | They register a vehicle and request a permit within 5 minutes |
| AT-19 | Added in Phase 3 | Create a one-time guest permit | No account. A new plate, a full area, a plate that has a permit, and entry at the gate | A numbered permit for today. It is refused when the area is full or the plate has a permit. Entry deletes it |

## 2. Automated tests

Run `pytest`. The suite has five parts:

- **Acceptance tests** (`test_acceptance.py`): the table above.
- **Guest permit tests** (`test_guest_permits.py`): creating, refusing, using and deleting permits.
- **Unit tests** (`test_models.py`, `test_services.py`): validation, state changes, transactions, two
  gates competing for the last space, and 600 random gate events compared with an independent count.
- **Website tests** (`test_web.py`, `test_launcher.py`): every page for every role, a full journey from
  registering a car to paying a fine, opening the browser, and attacks such as forged forms, typed
  scripts and opening another role's pages.
- **Desktop tests** (`test_views.py`): the same journey with real buttons in the optional window.

GitHub runs the suite after every push.

## 3. Manual test script

Start with fresh sample data (see the README). Fill in the last column as you go.

| Step | Do this | Expected | Pass or fail |
| --- | --- | --- | --- |
| M-01 | Double-click `SmartCampusParking.exe` | Chrome opens the website. The login page lists three areas and their free spaces | |
| M-02 | Log in with a wrong password | "The email or password is incorrect." | |
| M-03 | Create a student account and log in | The Vehicles and permits page opens | |
| M-04 | Register plate `TST 100`, then `TST 100` again | The first is saved. The second is rejected | |
| M-05 | Request a permit for Library | The permit appears as Pending | |
| M-06 | Log in as the guard and check entry for `TST 100` at Library | Red: the request has not been approved yet | |
| M-07 | Log in as the administrator and approve the request | The message shows the date the permit ends | |
| M-08 | As the guard, check entry for `TST 100` at Main Gate, then at Library | Red: not valid for Main Gate. Then green, with a space number | |
| M-09 | Open Free spaces | Library has one more car and a red LED | |
| M-10 | Record the exit of `TST 100` from Library | Green. The space is free again | |
| M-11 | Report a violation for `TST 100` | The report appears as Reported | |
| M-12 | As the administrator, confirm it with a fine of 150, then mark it paid | The status changes to Confirmed, then Paid | |
| M-13 | Log in with the account from M-03 and open My violations | The paid fine is listed | |
| M-14 | Create a visitor permit for tomorrow, then check entry today | Red: the permit is only valid tomorrow | |
| M-15 | Make the browser window as narrow as a phone | The menu moves to the top and every page stays readable | |
| M-16 | Close the black window, start the website again and check Records | Everything is still there | |
| M-17 | Log out. On the login page choose the guest permit, enter `GST 100` and pick Library | A permit number appears. Asking again for `GST 100` is refused | |
| M-18 | As the guard, check entry for `GST 100` at Library, then open Records as the administrator | Green. The guest permit is no longer listed | |
