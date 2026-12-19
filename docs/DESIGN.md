# Phase 3: Refined design

This document refines the Phase 2 design (Section 11 class diagram, Section 12 sequence diagrams and
Section 14 state diagrams) and shows where each part is in the code.

## 1. Architecture

The application uses MVC. The model is split into entities, services and storage, so that each part
has one job.

```mermaid
flowchart TD
    W["Website<br/>HTML pages"] -->|user input| C
    V["Desktop window (optional)<br/>Qt pages"] -->|user input| C["Controllers<br/>parse input, hold the session"]
    C -->|calls| S["Services<br/>use cases, role checks, transactions"]
    S --> M["Entities<br/>business rules and state changes"]
    S --> I["Repository interfaces"]
    R["SQLite repositories"] -.->|implement| I
    C -->|records| V
    C -->|records| W
```

- **Views** show data and pass on what the user typed. They contain no business rules.
- **Controllers** turn text into dates, amounts and IDs, and supply the logged-in user.
- **Services** run one use case each, inside one database transaction.
- **Entities** protect their own state. For example, only `RegularPermit.approve` can make a pending
  permit active.

The website (`web/`) is the main set of views. There is also an optional desktop window (`views/`). Both
use the same controllers, so the second one needed no new business rules. This is the main benefit of MVC in this
project.

The website creates a separate `Application`, with its own database connection and session, for each
request. Users therefore never share state.

`application.py` is the only file that chooses concrete classes.

## 2. Refined class diagram

### Users

```mermaid
classDiagram
    class User {
        <<abstract>>
        -str user_id
        -str name
        -str university_id
        -str email
        -str password_hash
        +role() UserRole*
        +permitted_actions() frozenset~Action~*
        +can(action: Action) bool
        +update_profile(name: str) None
    }
    class PermitApplicant {
        <<abstract>>
        +MAX_VEHICLES = 2
        +register_vehicle(vehicle_id, plate_number, on_date, vehicles_owned) Vehicle
        +request_regular_permit(permit_id, vehicle, area_id, on_date) RegularPermit
    }
    class ParkingAdministrator {
        +decide_permit(request, approved, on_date, calendar) None
        +create_visitor_permit(permit_id, plate_number, area_id, on_date, expiry_date) VisitorPermit
        +review_violation(violation, fine_amount) None
    }
    class SecurityGuard {
        +report_violation(violation_id, plate_number, reason, report_date) Violation
    }
    User <|-- PermitApplicant
    PermitApplicant <|-- Student
    PermitApplicant <|-- UniversityEmployee
    User <|-- ParkingAdministrator
    User <|-- SecurityGuard
```

### Parking records

```mermaid
classDiagram
    class Vehicle {
        -str vehicle_id
        -str owner_id
        -str plate_number
        -date registration_date
    }
    class Permit {
        <<abstract>>
        -str permit_id
        -str plate_number
        -str area_id
        -date issue_date
        -date expiry_date
        -PermitStatus status
        +kind() str*
        +status_on(day: date) PermitStatus
        +is_active(on_date: date) bool
        +valid_for(area_id: str) bool
        +revoke(on_date: date) None
    }
    class RegularPermit {
        -str applicant_id
        -str semester
        -date decision_date
        +approve(on_date: date, semester: Semester) None
        +deny(on_date: date) None
    }
    class VisitorPermit {
        +is_active(on_date: date) bool
    }
    class GuestPermit {
        +single_use() bool
    }
    class ParkingArea {
        -str area_id
        -str name
        +capacity() int
        +occupied_spaces() int
        +available_spaces() int
        +state() AreaState
        +admit(plate_number: str) ParkingSpace
        +release(plate_number: str) ParkingSpace
        +resize(capacity: int) None
    }
    class ParkingSpace {
        -int number
        -str plate_number
        +occupied() bool
        +led_status() LEDStatus
        +occupy(plate_number: str) None
        +release() None
    }
    class AccessRecord {
        +str record_id
        +datetime timestamp
        +EntryExitType action
        +AccessDecision decision
        +str plate_number
        +str area_id
        +str reason
    }
    class Violation {
        -str violation_id
        -str plate_number
        -str reason
        -date report_date
        -str reporter_id
        +status() ViolationStatus
        +confirm(amount: Decimal) Fine
        +dismiss() None
        +mark_paid(on_date: date) None
    }
    class Fine {
        -Decimal amount
        -date payment_date
        +paid() bool
        +mark_paid(on_date: date) None
    }
    class PermitApplicant
    class SecurityGuard
    class ParkingAdministrator
    Permit <|-- RegularPermit
    Permit <|-- VisitorPermit
    PermitApplicant "1" --> "0..2" Vehicle : registers
    PermitApplicant "1" --> "0..*" RegularPermit : requests
    ParkingAdministrator "1" --> "0..*" VisitorPermit : creates
    SecurityGuard "1" --> "0..*" Violation : reports
    Vehicle "0..1" -- "0..*" Permit : plate number
    Permit "0..*" --> "1" ParkingArea : valid for
    VisitorPermit <|-- GuestPermit
    ParkingArea "1" *-- "1..*" ParkingSpace : contains
    ParkingArea "1" <-- "0..*" AccessRecord : at
    Violation "1" *-- "0..1" Fine : may have
```

### Gate services

```mermaid
classDiagram
    class GateService {
        +enter(actor, plate_number, area_id) AccessRecord
        +leave(actor, plate_number, area_id) AccessRecord
    }
    class EntryRule {
        <<abstract>>
        +refusal(request: EntryRequest) str*
    }
    class GateDevice {
        <<abstract>>
        +send(record: AccessRecord) None*
    }
    class PermitRepository {
        <<interface>>
    }
    class ParkingAreaRepository {
        <<interface>>
    }
    GateService o-- EntryRule : checks in order
    GateService --> GateDevice
    GateService --> PermitRepository
    GateService --> ParkingAreaRepository
    EntryRule <|-- NotAlreadyParkedRule
    EntryRule <|-- ActivePermitRule
    EntryRule <|-- PermittedAreaRule
    EntryRule <|-- FreeSpaceRule
    GateDevice <|-- SimulatedGate
    PermitRepository <|.. SqlitePermitRepository
    ParkingAreaRepository <|.. SqliteParkingAreaRepository
```

## 3. Refined gate entry sequence (from SD3)

```mermaid
sequenceDiagram
    actor Guard as Security guard
    participant View as Gate page
    participant Controller as GateController
    participant Service as GateService
    participant Rules as EntryRule (each)
    participant Area as ParkingArea
    participant Gate as GateDevice
    Guard->>View: plate and area
    View->>Controller: enter(plate, area_id)
    Controller->>Service: enter(user, plate, area_id)
    Service->>Service: check the guard's role, start a transaction
    Service->>Rules: refusal(request)
    alt every rule passes
        Service->>Area: admit(plate)
        Area-->>Service: ParkingSpace
        Service->>Service: save the area and an Allowed record, delete a used guest permit
    else a rule refuses
        Rules-->>Service: reason
        Service->>Service: save a Denied record
    end
    Service->>Gate: send(record)
    Service-->>View: AccessRecord
    View-->>Guard: green or red result with the reason
```

## 4. SOLID

| Principle | Where it is applied |
| --- | --- |
| Single responsibility | In Phase 2, `User` handled login and `SecurityGuard` ran the gate check. Login is now in `AccountService`, hashing in `PasswordHasher`, and gate checks in `GateService`. |
| Open/closed | Each gate check is an `EntryRule`. A new check, such as blocking cars with unpaid fines, is a new class added to the list. `GateService` does not change. |
| Liskov substitution | `VisitorPermit` narrows `is_active` to one day, and the gate uses it like any other `Permit`. Every `User` subclass works wherever a `User` is expected. |
| Interface segregation | Each record type has its own small repository interface, so a service receives only the storage it needs. |
| Dependency inversion | Services depend on the abstract `UnitOfWork`, repositories, `PasswordHasher` and `GateDevice`. SQLite and the simulated gate are passed in by `application.py`. Tests pass in a fixed clock and a recording gate. |

## 5. Object-oriented principles

| Principle | Example |
| --- | --- |
| Encapsulation | Entity data is private with read-only properties. Status changes only through methods that check the current state. |
| Inheritance | `Student` and `UniversityEmployee` share `PermitApplicant`. Both permit types share `Permit`. |
| Polymorphism | `user.can(action)`, `permit.is_active(day)` and `rule.refusal(request)` behave differently in each subclass. |
| Abstraction | `User`, `Permit`, `EntryRule`, `GateDevice` and the repositories are abstract classes. |

## 6. What changed since Phase 2, and why

| Phase 2 | Phase 3 | Reason |
| --- | --- | --- |
| Two class diagrams with different names (`Staff`, `Admin`, `GateRecord` in one; `UniversityEmployee`, `ParkingAdministrator`, `AccessRecord` in the other) | The names from the Phase 2 report | They match the sequence and state diagrams |
| SD5 shows the student marking a fine as paid | Only the administrator can | FR11 and the Phase 1 constraints say so |
| SD3 (gate) and SD6 (sensor) both change the occupied count | Only the gate changes it, by giving the car a space | One car would be counted twice. Sensors are out of scope |
| `occupiedSpaces` and `ledStatus` are stored values | Both are calculated from the spaces | They can never disagree with the real occupancy |
| `updateOccupancy(delta)` | `admit(plate)` and `release(plate)` | The count can only move by one, for a known car |
| `Permit` has no link to its area in the Phase 2 attributes | `area_id` on every permit | FR8 checks the permitted area |
| `Expired` is a stored state | Calculated from the expiry date | A permit expires on time without a background job |
| No Section 10 in the Phase 2 report | [TEST_PLAN.md](TEST_PLAN.md) | The brief requires an acceptance test for every requirement |

## 7. Business rules added in Phase 3

These fill gaps in Phases 1 and 2.

| Rule | Reason |
| --- | --- |
| Semesters are Fall (1 Sep to 31 Jan), Spring (1 Feb to 30 Jun) and Summer (1 Jul to 31 Aug). A permit ends with the semester in which it was approved | Phase 1 says a permit lasts one semester but gives no dates |
| A regular permit is for one parking area, chosen in the request | FR8 checks where the permit is allowed |
| A visitor permit works only on its expiry date, and can be created up to 30 days ahead | This keeps "one day" true when the administrator prepares it in advance |
| A guest can create a permit for today without an account, if the area has a free space. Guests who have a permit but have not arrived count as using a space | Guests should not receive more permits than there are spaces |
| A guest permit is deleted when the car enters. The gate log keeps its number | It works for one entry |
| A plate with a pending, active or revoked permit cannot get a guest permit, and neither can a car that has entered today | One permit for each plate, and a revoked permit cannot be replaced by a guest permit |
| A vehicle that is inside cannot enter again, and can only leave the area it is in | Otherwise the counts would be wrong |
| The permit is not checked on exit | A car must be able to leave after its permit expires |
| Plates ignore spaces, hyphens and letter case. Arabic letters and digits are accepted | `abc-123` and `ABC 123` are the same car |
| A violation can name an unregistered plate | Cars without a permit also break rules |
| Only students and employees can sign up. Administrator and guard accounts come with the sample data | Nobody should be able to make themselves an administrator |

## 8. Requirements in the code

| Requirement | Code |
| --- | --- |
| FR1, FR2 | `services/accounts.py`, `web/server.py` |
| FR3 | `services/vehicles.py`, `web/pages.py` |
| FR4, FR5, FR7 | `services/permits.py`, `web/pages.py` |
| Guest permits | `services/guest_permits.py`, `web/templates/guest.html` |
| FR6, UC09 | `services/areas.py`, `models/parking.py`, `web/templates/spaces.html` |
| FR8, FR9 | `services/gate.py`, `services/entry_rules.py`, `web/pages.py` |
| FR10, FR11 | `services/violations.py`, `web/pages.py` |
| FR12 | `services/records.py`, `web/pages.py` |

## 9. Website security

| Risk | Protection |
| --- | --- |
| Opening a page or sending a command without the right role | The services check the role on every call. Pages also return error 403 |
| Forms sent from another website (CSRF) | Every form carries a secret token |
| Typed text running as code (XSS) | Templates escape all values, and a content security policy blocks inline scripts |
| SQL injection | Every query uses parameters |
| Changed login cookies | Cookies are signed with a random key that is not in the repository |

## 10. Limits of the prototype

- The database is one SQLite file. This suits a prototype, but a whole university needs a database
  server. Only the repository classes would change.
- The website does not limit repeated login attempts, and changing a password does not log out other
  browsers.
- The gate, the LEDs and the sensors are simulated on screen.
- There is no screen for creating administrator or guard accounts, and no password reset.
