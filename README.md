[README.md](https://github.com/user-attachments/files/36373358/README.md)
Team leader : CHANDU VENKAT ROHITH
Team members : BITTU PRASANTH GOPAL VARMA – 2025DAMBT10248
CHANDU VENKAT ROHITH – 2025DAMBT10303
BURLAGADDA SAI PRABHU MITHRA – 2025DAMBT10276
BYRAGANI DHEERAJ – 2025DAMBT10275
CHEJA NIKHILESWAR – 2025DAMBT10311

# Clinic Appointment Booking System (CABS)

A web-based Clinic Appointment Booking System built with **Python Flask**,
**SQLAlchemy** and **Bootstrap 5**. It implements the design described in the
ABL report: doctor profiles and weekly schedules, patient registration, free-slot
availability, booking with double-booking prevention, token numbers, check-in,
no-show tracking, role-based access and reports.

## Roles

| Role | What they can do |
| --- | --- |
| Patient | Register (via reception), search doctors, view free slots, book, cancel, reschedule, view appointments |
| Receptionist | Register patients, book on behalf of patients, check-in, collect fee, mark no-show |
| Doctor | View today's queue, update consultation status (`In Consultation`, `Completed`) |
| Administrator | Add doctors and weekly schedules, view/manage doctors, generate reports |

## Tech stack

- **Backend:** Python 3, Flask
- **ORM:** SQLAlchemy (Flask-SQLAlchemy)
- **Database:** SQLite by default (zero setup) · MySQL 8.0 supported via `DATABASE_URL`
- **Frontend:** HTML5, Bootstrap 5 (responsive)
- **Auth:** session-based login, hashed passwords, role-based access control

## Run it

```bash
cd Clinic_Appointment_Booking_System
python -m pip install -r requirements.txt
python run.py
```

Then open <http://127.0.0.1:5000>. The database (`clinic.db`) is created and
seeded automatically on first run.

### Demo accounts

| Role | User ID | Password |
| --- | --- | --- |
| Administrator | `admin` | `admin@123` |
| Receptionist | `reception` | `reception@123` |
| Doctor | `dr.arun.sharma` | `doctor@123` |
| Patient | `ravi` | `patient@123` |

New doctors created from the admin panel get the password `doctor@123`.

## Using MySQL 8.0 (as in the report)

```bash
python -m pip install PyMySQL
# create the database first, e.g. CREATE DATABASE clinic_db;
set DATABASE_URL=mysql+pymysql://root:password@localhost/clinic_db
python run.py
```

The same models create the `users`, `doctors`, `doctor_schedules`, `patients`
and `appointments` tables.

## Project structure

```
Clinic_Appointment_Booking_System/
├── app.py                 # application factory + template filters
├── config.py              # configuration + clinic rules
├── extensions.py          # SQLAlchemy instance
├── models.py              # users, doctors, schedules, patients, appointments
├── services.py            # slot generation, booking, check-in, reports (business logic)
├── auth_utils.py          # current user + role-based access decorators
├── seed.py                # demo data
├── run.py                 # entry point
├── requirements.txt
├── templates/             # Bootstrap 5 UI for all four roles
└── blueprints/
    ├── auth.py            # login / logout / dashboard routing
    ├── patient.py         # patient portal
    ├── reception.py       # reception desk
    ├── doctor.py          # doctor dashboard
    └── admin.py           # admin panel + reports
```

## Clinic rules implemented

| Rule | Value |
| --- | --- |
| Slot duration | 15 minutes |
| Booking window | Up to 30 days in advance |
| Active bookings per patient | One per doctor per day |
| Cancellation / rescheduling | Up to 2 hours before the slot |
| No-show | Marked 15 minutes after the slot time |
| Token number | Generated on booking, in slot order |
| Consultation fee | Collected at check-in |

## How double booking is prevented

Before a booking is confirmed the service layer **re-checks the slot inside a
critical section** (`services.book_appointment`) against active appointments and
only then commits, returning *"That slot is no longer available"* to the second
caller. The database schema keeps one row per booking and cancelled slots are
excluded from the availability check, so a released slot can be booked again.

