# Lifeline Technical Documentation

## 1. Overview

Lifeline is a university blood donation coordination application. It provides
browser workflows for donors and requesters and API operations for coordinators
and medical staff. This document describes the Phase 2 integration baseline.
The SRS contains the requirements for the complete system.

## 2. Architecture

```mermaid
flowchart LR
    Browser[HTML, CSS and JavaScript] -->|JSON and session cookie| Flask[Flask application]
    Flask --> Auth[Authentication and donor routes]
    Flask --> Requester[Requester blueprint]
    Flask --> Staff[Staff workflow blueprint]
    Auth --> DB[MySQL connector]
    Requester --> DB
    Staff --> DB
    DB --> MySQL[(MySQL)]
```

Flask serves the root HTML and an allowlist of frontend assets. Browser code
uses the same origin API when served on the local application port. The
frontend also has a local API fallback for separate development servers.
The backend uses parameterized SQL and closes cursors and connections after use.

## 3. Repository layout

| Location | Purpose |
| --- | --- |
| `index.html`, `script.js`, `style.css` | Main application views and interactions |
| `blood-request.html`, `forms.js`, `forms.css` | Blood request submission page |
| `backend/app.py` | Flask app, authentication, donor operations and statistics |
| `backend/requesters.py` | Requester profile, request management and donor search |
| `backend/staff_workflows.py` | Staff access checks, medical review and booking operations |
| `backend/database.py` | MySQL connection factory |
| `database/schema.sql` | Initial database definitions |
| `database/migrations/` | Changes for existing database installations |
| `tests/`, `scripts/init_test_db.py` | Automated tests and isolated test schema setup |
| `.github/workflows/ci.yml` | GitHub Actions test workflow |
| `team-contributions/` | Original team files retained for review |

## 4. Database design

| Table | Primary key | References |
| --- | --- | --- |
| users | User_ID | Unique email |
| donor_profile | DONOR_ID | users.User_ID |
| medical_form | Form_ID | donor_profile.DONOR_ID |
| blood_request | Request_ID | users.User_ID as requester |
| donor_response | Response_ID | blood_request.Request_ID and donor_profile.DONOR_ID |
| booking | Booking_ID | donor_response.Response_ID |

The user role enum contains Donor, Requester, Coordinator and Medical Staff.
Medical form review starts at Pending. A booking has separate booking and
donation statuses. The database view `donor_details_view` joins user and donor
profile information. Consult the schema for exact column types and enum values.

## 5. Local setup

1. Install Python and MySQL. The CI environment uses Python 3.12 and MySQL 8.4.
2. Create a virtual environment and install the backend dependencies.
3. For a fresh database, run `database/schema.sql` in MySQL.
4. For an existing database, back it up and inspect its schema. Apply the
   eligibility rename migration only if the old column name is present.
   Apply `002_staff_roles.sql` to enable staff roles.
5. Set the environment variables in an ignored `backend/.env` file.
6. Start Flask from the repository root and open the local address.

### Windows PowerShell

```powershell
python -m venv backend/venv
.\backend\venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\backend\venv\Scripts\python.exe backend/app.py
```

Open `http://127.0.0.1:5000/`. The app defaults to port 5000. The development
server is intended for local use.

### Environment configuration

| Variable | Purpose |
| --- | --- |
| DB_HOST, DB_PORT | MySQL address and port |
| DB_USER, DB_PASSWORD | Database account credentials |
| DB_NAME | Database name |
| FLASK_SECRET_KEY | Private key for signing sessions |
| FLASK_COOKIE_SECURE | Set to true when serving over HTTPS |
| CORS_ORIGINS | Comma separated list of trusted development origins |
| HOST, PORT | Local server binding settings |

Never commit the environment file or real credentials. Use a distinct database
and secret for each deployment environment.

## 6. Authentication and authorization

Registration accepts donor and requester roles and hashes passwords with
Werkzeug. Login verifies the hash and stores the user ID and role in a signed
session cookie. Logout clears the session. Staff accounts are created by a
trusted operator using the Flask command documented in `docs/staff-workflows.md`.
Staff routes check the current database role. Requester and donor operations
use the authenticated user's identity to restrict access to owned records.

For public use, configure a strong private session key and HTTPS. Review CSRF
protection, rate limiting, session revocation, logging and data retention before
handling real personal or medical information. The fallback development secret
is unsuitable for public deployment.

## 7. API reference

Paths below are relative to `/api`. Send JSON for write requests and include
the session cookie for protected operations. Errors generally return an
`error` message with an HTTP status such as 400, 401, 403, 409 or 503.

| Method and path | Access | Input or result |
| --- | --- | --- |
| POST /auth/register | Public | firstName, lastName, email, password, phone, dateOfBirth, role |
| POST /auth/login | Public | email and password; returns user |
| POST /auth/logout | Session | Clears session |
| GET /auth/me | Session | Current user |
| GET /health | Public | Application health |
| GET /stats | Public | Aggregate donor and donation counts |
| GET /donor/profile | Donor | Own profile or pending draft |
| PUT /donor/profile | Donor | city and availability |
| GET /donor/overview | Donor | Profile, screening status, counts and matching requests |
| POST /donor/medical-form | Donor | bloodType, consent and nine answers |
| PUT /donor/availability | Donor | availability |
| POST /donor/responses | Donor | requestId and accept or decline response |
| GET /donor/activity | Donor | Own response and booking history |
| GET /requester/profile | Requester | Own profile |
| GET /requester/requests | Requester | Own requests |
| POST /requester/requests | Requester | bloodType, quantity, location, hospitalName, requiredDate |
| PUT /requester/requests/{id} | Requester | status set to Cancelled for an owned pending request |
| GET /donors/search | Requester | Optional bloodType and location query parameters |
| GET /requests/{id}/responses | Request owner or Coordinator | Responses for a request |
| PUT /requests/{id}/status | Coordinator | status transition |
| GET /staff/medical-forms | Staff | Pending forms |
| PUT /staff/medical-forms/{id} | Staff | decision set to Approved or Rejected |
| PUT /staff/responses/{id}/status | Coordinator | status for a pending response |
| POST /staff/bookings | Coordinator | responseId and future appointment |
| PUT /staff/bookings/{id}/status | Coordinator | Booking status |
| PUT /staff/bookings/{id}/donation-status | Medical Staff | Donation status |

Staff in the medical form routes means Coordinator or Medical Staff. Consult
the route implementations for response field names and validation details.
The database health endpoint `/db-check` is intended for local diagnostics.

## 8. Workflow behavior

### Donor onboarding

After registration, a donor selects a city and availability. The initial
profile is held in the session until blood type, consent and all medical
answers are submitted. The form remains Pending until an authorized staff
member makes a decision. Approved available donors can see matching requests.
Current matching uses exact blood type and governorate.

### Request lifecycle

A requester submits a valid request and can cancel their own pending request.
Coordinators can move requests through the allowed status transitions.
Requesters can search for approved available donors and view responses to
their own requests.

### Booking and donation

Coordinators create a booking for an accepted response with a future
appointment. Booking status can be confirmed, rejected or cancelled according
to the current state. Medical staff update donation status for confirmed
bookings after the appointment begins. The schema stores appointment time
and donation status, with no separate completion timestamp.

## 9. Continuous integration

GitHub Actions runs on pushes, pull requests and manual dispatch. The workflow
installs Python dependencies, checks JavaScript syntax, initializes a disposable
MySQL schema and runs the unittest suite. See `docs/ci.md` for local commands.

Database independent tests run with

```powershell
python -m unittest discover -s tests -v
```

MySQL workflow tests require an explicitly configured disposable
`lifeline_ci_test` database. Never run them against a database containing
real records. Current coverage includes selected authentication, donor and
requester flows. Staff workflows need additional integration tests.

## 10. Deployment and operations

Public hosting and continuous deployment remain to be configured. Choose a
Flask hosting environment and a separate MySQL database, supply secrets through
the hosting platform and use HTTPS with secure cookies. Run migrations against
the intended environment after backup and review. Use a production WSGI server
and restrict database access. Configure deployment only after credentials and
hosting are ready, then verify registration, login and role workflows using
fictional data. Maintain a rollback plan and monitor deployment failures.

## 11. Known implementation boundaries

* Staff API operations exist; staff dashboards and their browser integration
  still need completion.
* Staff role migration must be applied to existing databases before provisioning.
* The database has no separate review audit table or donation completion time.
* Broader blood compatibility matching needs agreed clinical rules.
* Public deployment, CD and a live URL remain outstanding.
* Diagram and Scrum documents should be maintained alongside implementation
  changes and reviewed by the team.

## 12. Sequence and data models

```mermaid
sequenceDiagram
    actor D as Donor
    actor R as Requester
    actor C as Coordinator
    actor M as Medical staff
    participant A as Flask API
    participant DB as MySQL
    D->>A: Submit medical form
    A->>DB: Save pending form
    M->>A: Record review decision
    A->>DB: Update review status
    R->>A: Create blood request
    A->>DB: Save pending request
    C->>A: Review request
    A->>DB: Update request status
    D->>A: Respond to open request
    A->>DB: Save response
    C->>A: Create and confirm booking
    A->>DB: Save booking and request status
    M->>A: Record donation outcome
    A->>DB: Update donation status
    C->>A: Confirm fulfillment
    A->>DB: Complete request
```

```mermaid
erDiagram
    USERS ||--o| DONOR_PROFILE : has
    USERS ||--o{ BLOOD_REQUEST : creates
    DONOR_PROFILE ||--o{ MEDICAL_FORM : submits
    DONOR_PROFILE ||--o{ DONOR_RESPONSE : writes
    BLOOD_REQUEST ||--o{ DONOR_RESPONSE : receives
    DONOR_RESPONSE ||--o{ BOOKING : generates
```

The Draw.io source diagrams are in [diagrams](diagrams/). Open them in
Draw.io to inspect or edit. The schema remains the source of truth.

## 13. Deployment

See [deployment](deployment.md) for the gated Render demo, database setup,
verification and remaining limitations. Booking capacity conservatively
reserves at least one requested unit per active or completed booking. Actual
collected units are not stored, so staff must confirm fulfillment manually.
