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
- Help coordinators manage bookings and medical form approvals.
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
- Review donor medical forms.
- Approve or reject medical forms.
- Manage bookings by accepting or rejecting them.

### 4.4 Medical Staff / Nurse
- Log in to the system.
- Review donor medical forms during the donation visit.
- Update donation status.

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
- Review Donor Medical Forms
- Manage Booking
- Approve or Reject Medical Forms

### Medical Staff Features
- Review Medical Forms During Visits
- Update Donation Status

---

## 🔄 6. System Workflow

The general workflow of the system is as follows:

1. Users register and log in to the system.
2. A blood requester creates a blood donation request.
3. The system helps identify suitable donors.
4. Donors review and respond to available requests.
5. Accepted responses can lead to a donation booking.
6. The coordinator manages and confirms the booking.
7. The donor submits a medical form for review.
8. The coordinator reviews and approves or rejects the medical form.
9. Medical staff review the donor's medical information during the visit.
10. Medical staff update the donation status.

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

![Entity Relationship Diagram](docs/images/ERD.png)

### 9.2 Use Case Diagram

The Use Case Diagram illustrates the system actors and the interactions and functions available to each actor.

![Use Case Diagram](docs/images/UseCase.png)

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
2. Set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, and `DB_NAME` in `backend/.env`. Set a private `FLASK_SECRET_KEY` before using the app beyond local development. `CORS_ORIGINS` may be set to a comma-separated list of trusted local frontend origins.
3. From the project root, run `backend/venv/Scripts/python.exe backend/app.py` on Windows, or activate your Python environment with packages from `backend/requirements.txt` and run `python backend/app.py`.
4. Open `http://127.0.0.1:5000/`. Flask serves the existing frontend and API together; this is the recommended local setup.

### Integrated API

- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- `GET/PUT /api/donor/profile`, `PUT /api/donor/availability`, `GET /api/donor/overview`, `POST /api/donor/medical-form`, `POST /api/donor/responses`
- `GET /api/requester/profile`, `GET/POST /api/requester/requests`, `PUT /api/requester/requests/<id>`, `GET /api/donors/search`
- `GET /api/stats`
- Donor city and availability are held in the signed session until blood type and all nine schema-backed medical answers are submitted. The donor profile and form are then stored together. Review defaults to `Pending` and is never approved automatically.
- Donor search returns available donors whose latest medical review is approved. Matching uses exact blood type and governorate. Requesters can view and cancel their own pending requests.
- Coordinator actions, hospital partner counts, broader compatibility matching, and appointment/booking flows are outside Phase 1.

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

**Current Status:** Under Development

The initial database schema has been created using MySQL, including the required tables, primary keys, foreign keys, and database constraints.

Frontend and backend development will follow the database design phase.

---

## 📄 16. License

This project is developed for educational purposes as part of a university course.
