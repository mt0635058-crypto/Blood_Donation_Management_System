# Lifeline Blood Donation Management System

## Software Requirements Specification

Version 1.0  
Scope Phase 2  
Document status Requirements baseline with implementation status

## 1. Introduction

### 1.1 Purpose

Lifeline is a web application for coordinating blood requests, donor screening,
responses, appointments and donation status. This document defines the behavior
expected from the complete system and records the current implementation
boundaries for the development team and reviewers.

### 1.2 Intended audience

Students, supervisors, developers, testers and system operators use this
document to review scope, trace requirements to code and plan acceptance tests.

### 1.3 Scope

The system serves donors, blood requesters, coordinators and medical staff.
It records information needed for coordination and allows authorized staff to
make review decisions. Clinical decisions remain with qualified staff.
The project is an educational application. Real clinical deployment requires
additional security, privacy, operational and clinical review.

### 1.4 Terminology

| Term | Meaning |
| --- | --- |
| Donor | A user who submits a donor profile and medical form and can respond to matching requests. |
| Requester | A user who creates and tracks blood requests. |
| Coordinator | Staff responsible for reviewing and coordinating requests and bookings. |
| Medical Staff | Staff responsible for medical review and donation status during a visit. |
| Blood request | A record describing the required blood type, quantity, location and date. |
| Booking | An appointment associated with a donor response. |
| CI | Automated checks performed when code changes are pushed or proposed. |
| CD | Automated delivery or deployment after approved checks. |

## 2. System overview

### 2.1 Architecture

The browser loads HTML, CSS and JavaScript served by Flask. JavaScript sends
JSON requests to Flask API routes. Flask validates requests, checks access
and communicates with MySQL through the existing database connection module.
The database stores accounts, profiles, forms, requests, responses and bookings.
GitHub Actions runs automated checks with an isolated MySQL service.

### 2.2 Components

| Component | Responsibility |
| --- | --- |
| `index.html`, `script.js`, `style.css` | Home, authentication, donor and requester workspaces. |
| `blood-request.html`, `forms.js`, `forms.css` | Blood request form and its presentation. |
| `backend/app.py` | Flask setup, authentication, donor workflows and statistics. |
| `backend/requesters.py` | Requester profile, requests and donor search. |
| `backend/staff_workflows.py` | Staff permissions, medical review, request and booking status operations. |
| `backend/database.py` | MySQL connection configuration. |
| `database/schema.sql` | Tables, relationships and database view. |
| `database/migrations/` | Changes for existing database installations. |
| `.github/workflows/ci.yml` | Automated test workflow. |
| `team-contributions/` | Original team contributions retained for review. |

### 2.3 Assumptions and dependencies

The application requires Python, the packages in `backend/requirements.txt`,
MySQL and a modern browser. Database configuration is supplied through
environment variables. Existing databases must be checked and backed up before
applying migrations. Staff accounts are provisioned by a trusted operator.

## 3. User roles and permissions

| Role | Permitted activities |
| --- | --- |
| Visitor | View the home page and public aggregate statistics; register as a donor or requester. |
| Donor | Manage own profile, submit medical forms, view matching requests, respond and view own activity. |
| Requester | Create and view own requests, cancel eligible requests, search approved available donors and view responses to owned requests. |
| Coordinator | Review pending forms, coordinate requests and responses, create and manage bookings. |
| Medical Staff | Review forms and update donation status for eligible bookings. |
| Trusted operator | Configure the application and provision staff accounts through the server console. |

Staff roles require the role migration on existing databases. Public registration
accepts donor and requester roles only.

## 4. Functional requirements

The identifiers below support review and test traceability. The word shall
describes required behavior for the completed product.

### 4.1 Accounts and authentication

| ID | Requirement |
| --- | --- |
| FR-01 | The system shall register donors and requesters using name, email, password, phone, date of birth and role. |
| FR-02 | The system shall validate required fields, email format, password length and birth date, and reject duplicate email addresses. |
| FR-03 | The system shall store password hashes and verify credentials on login. |
| FR-04 | The system shall establish an authenticated session, expose the current account and clear the session on logout. |
| FR-05 | The system shall restrict protected operations by role and ownership. |
| FR-06 | A trusted operator shall be able to create staff accounts without exposing staff registration to visitors. |

### 4.2 Donor workflows

| ID | Requirement |
| --- | --- |
| FR-07 | A donor shall select a supported city and availability and provide a valid blood type. |
| FR-08 | A donor shall provide consent and answer all nine medical form questions before submission. |
| FR-09 | New forms shall start in Pending status and await an explicit authorized review. |
| FR-10 | A donor shall view profile, screening status, completed donation count and matching requests. |
| FR-11 | Only approved, available donors shall receive matching requests based on exact blood type and city. |
| FR-12 | An eligible donor shall accept or decline a matching request once. |
| FR-13 | A donor shall view their own response and booking history. |
| FR-14 | A donor shall change availability after approval. |

### 4.3 Requester workflows

| ID | Requirement |
| --- | --- |
| FR-15 | A requester shall create a blood request with blood type, quantity, governorate, hospital name and required date. |
| FR-16 | The system shall validate request quantity, supported values and required date. |
| FR-17 | A requester shall view their requests and filter by status or hospital name. |
| FR-18 | A requester shall cancel their own pending request. |
| FR-19 | A requester shall search for approved available donors by blood type and governorate. |
| FR-20 | A requester shall view responses associated with their own requests. |

### 4.4 Staff workflows

| ID | Requirement |
| --- | --- |
| FR-21 | Authorized staff shall list pending medical forms and explicitly approve or reject a pending form. |
| FR-22 | A coordinator shall update request status through permitted transitions. |
| FR-23 | A coordinator shall review pending donor responses. |
| FR-24 | A coordinator shall create one booking for an accepted response with a future appointment time. |
| FR-25 | A coordinator shall confirm, reject or cancel eligible bookings. |
| FR-26 | Medical staff shall update donation status for confirmed bookings after the appointment begins. |
| FR-27 | Staff workspaces shall provide authorized users with the data and controls needed for review, booking and donation status workflows. |

### 4.5 Public information

| ID | Requirement |
| --- | --- |
| FR-28 | The home page shall display aggregate donor and completed donation counts derived from MySQL. |
| FR-29 | The application shall handle unavailable statistics without presenting invented counts. |

## 5. Business rules

* A donor profile references the corresponding user account.
* A medical form references a donor profile and defaults to Pending.
* Requesters can access their own requests. Staff access is role restricted.
* Donor search and matching use exact blood type and location in the current implementation.
* A request starts as Pending. Coordinator transitions include Approved,
  Rejected or Cancelled from Pending, Processing or Cancelled from Approved,
  and Completed from Processing.
* A booking requires an Accepted donor response and a future appointment.
* Booking status and donation status are separate values.
* Staff must make explicit decisions. Medical forms require review.
* Dates and times are interpreted in the server's local time zone in the
  current booking implementation.

## 6. Data requirements

| Table | Key and relationships | Main data |
| --- | --- | --- |
| `users` | User_ID primary key; unique Email | Names, email, password hash, role, phone, birth date |
| `donor_profile` | DONOR_ID references users | City, blood type, availability |
| `medical_form` | Form_ID primary key; Donor_ID references donor_profile | Nine Yes/No answers, review status |
| `blood_request` | Request_ID primary key; Requester_ID references users | Blood type, quantity, location, hospital, dates, status |
| `donor_response` | Response_ID primary key; references request and donor profile | Response status and date |
| `booking` | Booking_ID primary key; Response_ID references donor_response | Appointment date, booking status, donation status |

The `donor_details_view` joins users and donor profiles. Existing migrations
cover the eligibility column name and staff role values. The schema has no
separate donation completion timestamp or review audit table.

## 7. External interfaces

### 7.1 User interface

The interface provides navigation, sign-in and sign-up forms, donor onboarding,
medical form entry, requester search and tracking, and donor activity views.
Forms should show validation messages and loading or empty states. Staff
workspaces and responsive accessibility checks are Phase 2 deliverables.

### 7.2 API interface

All API paths below use the `/api` prefix. JSON responses contain the result
or an error message. Protected routes require the session cookie.

| Method and path | Purpose |
| --- | --- |
| POST /auth/register | Register a donor or requester |
| POST /auth/login | Authenticate |
| POST /auth/logout | End session |
| GET /auth/me | Return current account |
| GET, PUT /donor/profile | Read or update donor profile |
| GET /donor/overview | Read donor overview |
| GET /donor/activity | Read own response and booking history |
| PUT /donor/availability | Change approved donor availability |
| POST /donor/medical-form | Submit consent and medical answers |
| POST /donor/responses | Respond to a matching request |
| GET /requester/profile | Read requester profile |
| GET, POST /requester/requests | List or create requests |
| PUT /requester/requests/<id> | Cancel an owned pending request |
| GET /donors/search | Search approved available donors |
| GET /stats | Read public aggregate counts |
| GET /staff/medical-forms | List pending forms for authorized staff |
| PUT /staff/medical-forms/<id> | Record an explicit review decision |
| GET /requests/<id>/responses | List responses for an authorized user |
| PUT /requests/<id>/status | Change request status as coordinator |
| PUT /staff/responses/<id>/status | Review a pending response |
| POST /staff/bookings | Create a booking |
| PUT /staff/bookings/<id>/status | Change booking status |
| PUT /staff/bookings/<id>/donation-status | Change donation status |

### 7.3 Database and environment

The MySQL connector uses DB_HOST, DB_PORT, DB_USER, DB_PASSWORD and DB_NAME.
FLASK_SECRET_KEY controls signed sessions. FLASK_COOKIE_SECURE enables secure
cookies when served over HTTPS. CORS_ORIGINS limits allowed browser origins.
Credentials belong in environment configuration and must remain outside Git.

## 8. Nonfunctional requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | Passwords shall be hashed and sessions protected by a private secret. |
| NFR-02 | Access to personal and medical information shall be limited to authorized roles and owners. |
| NFR-03 | Public deployment shall use HTTPS and secure cookies. |
| NFR-04 | Database queries shall use parameters and errors shall be handled without exposing credentials. |
| NFR-05 | The interface shall support desktop and mobile layouts, keyboard use and readable form feedback. |
| NFR-06 | Normal requests should respond within approximately three seconds under agreed test conditions. |
| NFR-07 | State transitions shall preserve data consistency and reject unauthorized changes. |
| NFR-08 | Automated tests shall use an isolated database and fictional test data. |
| NFR-09 | Deployment shall use separate credentials and database configuration from local development. |

## 9. Security and privacy

Limit medical data access to authorized staff. Keep secrets out of commits and
logs. Use a private session secret and HTTPS for any public environment.
Staff account creation is restricted to the trusted console. Before public
deployment, review session configuration, CSRF protection, rate limiting,
logging, backup and retention policies. Avoid placing real medical data in
test fixtures or public demos.

## 10. Acceptance and testing

| Scenario | Expected result | Requirements |
| --- | --- | --- |
| Register and sign in | Valid account persists; invalid credentials are rejected | FR-01 to FR-05 |
| Submit donor form | Valid consent and answers create a Pending form | FR-07 to FR-09 |
| Search donors | Only approved available matching donors appear | FR-11, FR-19 |
| Create and cancel request | Owner can cancel a pending request; other users cannot | FR-15 to FR-18 |
| Donor activity | Only the donor's own responses and bookings appear | FR-12, FR-13 |
| Staff review | Authorized staff can review pending forms; other roles are denied | FR-21 |
| Booking lifecycle | Valid transitions succeed and invalid transitions are rejected | FR-22 to FR-26 |
| Deployment | HTTPS site connects to a separate database and passes smoke checks | NFR-03, NFR-09 |

The current CI checks Python routes, JavaScript syntax and selected MySQL
workflows. Expand the suite to cover staff routes, authorization, concurrency
and full browser workflows. Passing current CI establishes only the coverage
of the checks that ran.

## 11. Deployment and operations

For local development, install the backend requirements, configure MySQL in
an ignored backend/.env file and run backend/app.py. Open
http://127.0.0.1:5000/. Apply the appropriate database migrations after backup.
The staff role migration is required for existing installations.

Phase 2 requires an accessible HTTPS deployment, an isolated database,
environment secrets, automated deployment and a live link in the README.
Choose hosting and configure deployment credentials before enabling CD.
Monitor failed deployments and keep a rollback and database backup procedure.

## 12. Project delivery

Each student is expected to implement at least two features using dedicated
branches, individual commits and pull requests. Maintain the GitHub Project
backlog and milestones. Record actual Scrum meetings, decisions and actions
in the repository. Keep diagrams for use cases, classes, sequences and database
relationships aligned with the implemented system.

## 13. Current limitations and outstanding work

* Staff API routes exist. Staff dashboards and complete browser integration
  remain dependent on the remaining frontend work.
* Staff workflows need dedicated integration and authorization tests.
* Existing installations require the staff role migration before provisioning.
* CI is configured. Public deployment and CD require hosting configuration.
* Review broader blood compatibility rules with qualified stakeholders before
  extending exact matching.
* The schema does not record a separate completion time or review audit trail.
* Complete the UML diagrams, Scrum records and deployment link as Phase 2
  deliverables. Record actual meeting dates and decisions.

## 14. References

* `README.md` for local setup and application overview.
* `database/schema.sql` and `database/migrations/` for database definitions.
* `docs/ci.md` for the test workflow.
* `docs/staff-workflows.md` for staff setup and permissions.
* GitHub Phase 2 milestone and linked issues for delivery tracking.
