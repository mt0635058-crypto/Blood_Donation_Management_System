# 🩸 Blood Donation Management System

A web-based system developed as a university project to facilitate and organize the blood donation process by connecting blood donors with people who need blood.

---

## 📌 1. Project Overview

The Blood Donation Management System is designed to provide a centralized platform for managing blood donation requests, donor information, medical forms, and donation appointments.

The system connects blood requesters with suitable donors and allows coordinators and medical staff to manage and monitor the donation process.

## ❗ 2. Problem Statement

Finding suitable blood donors and organizing blood donation requests can be challenging when information is scattered across different communication channels.

This can lead to delays in finding available donors, difficulty tracking requests, and challenges in coordinating donation appointments and reviewing donor medical information.

The proposed system aims to address these challenges by providing an organized platform for managing the entire blood donation process.

## 🎯 3. Project Objectives

- Provide a centralized platform for blood donation management.
- Simplify the process of creating blood requests.
- Help requesters find suitable donors based on blood type and location.
- Allow donors to manage their availability.
- Organize donor responses and donation appointments.
- Maintain donor medical information for review.
- Help coordinators manage bookings and medical staff review donor forms.
- Allow medical staff to monitor and update donation status.

---

## 👥 4. System Actors

The system consists of four main actors:

### 4.1 Blood Requester
- Register and log in.
- Manage personal profile.
- Create blood requests.
- Search for available donors.
- Track blood request status.

### 4.2 Blood Donor
- Register and log in.
- Manage personal profile.
- Manage donation availability.
- Submit donor medical forms.
- Respond to blood donation requests.

### 4.3 Blood Donation Coordinator
- Log in to the system.
- Confirm donation bookings.
- Review blood requests and arrange or confirm bookings for accepted donor responses.
- Verify fulfillment before completing a request.

### 4.4 Medical Staff / Nurse
- Log in to the system.
- Review and approve or reject donor medical forms.
- Assess eligibility at the appointment and update donation status.

---

## ⚙️ 5. System Features

### User Management
- User Registration
- User Login and Logout
- Profile Management

### Blood Requester Features
- Create Blood Requests
- Search for Donors
- Track Request Status

### Blood Donor Features
- Respond to Blood Requests
- Manage Donation Availability
- Complete Donor Medical Forms

### Coordinator Features
- Confirm Booking
- Review Blood Requests
- Manage Bookings

### Medical Staff Features
- Review and Approve or Reject Medical Forms
- Update Donation Status

---

## 🔄 6. System Workflow

The general workflow of the system is as follows:

1. A donor registers, completes their profile and submits a medical form.
2. Medical staff explicitly approve or reject the latest form.
3. A requester creates a pending blood request.
4. A coordinator reviews the request. Approved requests are shown to matching, available donors.
5. A donor accepts or declines. The coordinator can create and confirm a booking for an accepted response.
6. At the appointment, medical staff confirm eligibility and record the donation outcome.
7. The coordinator verifies fulfillment before completing the request.


---

## 💻 7. Technologies Used

The project uses the following technologies:

| Technology | Purpose |
|---|---|
| HTML5 | Frontend Structure |
| CSS3 | Frontend Styling |
| JavaScript | Frontend Interactions |
| Python | Backend Programming |
| Flask | Backend Framework |
| MySQL | Database Management |

---

## 🗄️ 8. Database Design

The system uses MySQL as its relational database management system.

**Database Name:** `blood_donation_db`

The database consists of six main tables:

| Table Name | Description |
|---|---|
| users | Stores user accounts and personal information. |
| donor_profile | Stores donor-specific information, including blood type, city, and availability status. |
| medical_form | Stores donor medical information and review status. |
| blood_request | Stores blood donation requests and their details. |
| donor_response | Stores donor responses to blood requests. |
| booking | Stores donation appointments, booking status, and donation status. |

### Database Relationships

- Each user can have a donor profile.
- Each donor profile can have medical form information.
- Each user can create blood requests.
- Each blood request can receive donor responses.
- Each donor can respond to multiple blood requests.
- Each donor response can generate a booking.

The database uses Primary Keys and Foreign Keys to establish relationships and maintain data integrity.

---

## 📊 9. System Diagrams

### 9.1 Entity Relationship Diagram (ERD)

The ER Diagram illustrates the database entities, their attributes, and the relationships between them.

See the [database relationship model](docs/technical-documentation.md#12-sequence-and-data-models) and `database/schema.sql`.

### 9.2 Use Case Diagram

The Use Case Diagram illustrates the system actors and the interactions and functions available to each actor.

Open the [Use Case Diagram](docs/diagrams/lifeline-use-case.drawio) and [Class Diagram](docs/diagrams/lifeline-class-diagram.drawio) in Draw.io.

---

## 🔒 10. Non-Functional Requirements

### Performance
The system aims to provide responses within approximately 3 seconds under normal operating conditions.

### Security
- Secure password hashing.
- Role-based access control.
- Protection of user information.

### Reliability
The system should maintain consistent booking and donation statuses.

### Privacy
Personal and medical information should be protected from unauthorized access.

---


---

## 🛠️ 12. Installation & Setup

### Prerequisites

Before running the project, the following tools will be required:

- Python
- MySQL Server
- MySQL Workbench or another MySQL client
- Visual Studio Code
- Git

### Database Setup

1. Clone the project repository.
2. Open the MySQL client.
3. Execute the SQL script located at:

```text
database/schema.sql
```

4. The database and required tables will be created.

### Backend and Frontend Setup

The local backend, database configuration, and frontend launch steps are listed under **Local integrated app** below.

### Local integrated app

1. Create `blood_donation_db` by running the corrected `database/schema.sql` in this repository. It keeps the existing tables and fixes malformed DDL plus the duplicate `City ENUM` line. The active schema uses `Age_Eligibility`, matching the configured database. If upgrading a database created from the team branch's `ge_Eligibility` spelling, back it up and run `database/migrations/001_rename_ge_eligibility.sql` first. The migration preserves the column values.
2. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in `backend/.env`. Set a private `FLASK_SECRET_KEY` before using the app beyond local development. Set `FLASK_COOKIE_SECURE=true` when serving over HTTPS. `CORS_ORIGINS` may be set to a comma-separated list of trusted local frontend origins.
3. From the project root, run `backend/venv/Scripts/python.exe backend/app.py` on Windows, or activate your Python environment with packages from `backend/requirements.txt` and run `python backend/app.py`.
4. Open `http://127.0.0.1:5000/`. Flask serves the existing frontend and API together; this is the recommended local setup.

### Account recovery and support

Password reset and support require a private SMTP service. Set these environment variables on the server, keeping credentials out of Git.

- `FLASK_SECRET_KEY` with a stable, randomly generated value of at least 32 characters
- `PUBLIC_BASE_URL` with the application's HTTPS origin, or a loopback HTTP origin for local testing
- `SMTP_HOST`, `SMTP_PORT` (default 587), `SMTP_FROM`
- `SMTP_USER` and `SMTP_PASSWORD` if the SMTP server requires authentication
- `SUPPORT_EMAIL` for the support recipient

Mail uses STARTTLS. Without configuration, the forms report that the service is unavailable. Reset links expire after 20 minutes, are single-use, and invalidate existing sessions after a password change. The process-local rate limiter should be replaced with a shared limiter for multi-worker deployment.

The policy pages are educational drafts. Obtain institutional review before public or clinical use. Registration checks acknowledgement but the current schema does not record a versioned consent history.

### Staff setup

For an existing legacy database, follow [staff setup](docs/staff-workflows.md). Provision staff through the trusted console. Public registration cannot create staff accounts.

### Testing

Run `python -m unittest discover -s tests -v` and `node --test tests/staff-ui.test.cjs`. The MySQL workflow tests require the explicitly isolated configuration described in the GitHub Actions workflow. Never point test initialization at the project database.

### Integrated API

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `GET/PUT /api/donor/profile`, `PUT /api/donor/availability`, `GET /api/donor/overview`, `POST /api/donor/medical-form`, `POST /api/donor/responses`
- `GET /api/requester/profile`, `GET/POST /api/requester/requests`, `PUT /api/requester/requests/<id>`, `GET /api/donors/search`
- `GET /api/stats`, `GET /api/health`, `GET /api/ready`
- Donor city and availability are held in the signed session until blood type and all nine schema-backed medical answers are submitted. The donor profile and form are then stored together. Review defaults to `Pending` and is never approved automatically.
- Donor search returns available donors whose latest medical review is approved. Matching uses exact blood type and governorate. Requesters can view and cancel their own pending requests.
- Coordinators manage requests and bookings. Medical staff review forms and record donation outcomes.
- Hospital partner counts and broader compatibility matching are not implemented. Fulfillment requires coordinator confirmation because the schema does not record collected units per booking.

The dashboard reports completed bookings using `Donation_Status='Completed'`; its displayed last donation date uses `Appointment_Date` because the schema has no completion timestamp. Home statistics report total donor profiles, approved available donors, and completed bookings. Hospital partner counts are not available from the current schema.

---

## ▶️ 13. How to Run

Run the Flask application and open its local URL as described under **Local integrated app** above.

---

## 👨‍💻 14. Team Members

| Name | Role / Responsibility |
|---|---|
| Team Member 1 | To be assigned |
| Team Member 2 | To be assigned |
| Team Member 3 | To be assigned |
| Team Member 4 | To be assigned |
| Team Member 5 | To be assigned |

---

## 🚀 15. Project Status

**Current Status:** Integrated educational application with automated tests.

- [Software Requirements Specification](docs/SRS.md)
- [Technical documentation](docs/technical-documentation.md)
- [Scrum meeting summaries](https://github.com/mt0635058-crypto/Blood_Donation_Management_System/tree/docs/srs-only/docs/scrum) are maintained on the documentation branch.
- [CI](docs/ci.md) and [deployment instructions](docs/deployment.md)

Public deployment is not configured yet. A live link will be added after
approval, hosting setup and successful deployment. Clinical use requires
independent review.

---

## 📄 16. License

This project is developed for educational purposes as part of a university course.
