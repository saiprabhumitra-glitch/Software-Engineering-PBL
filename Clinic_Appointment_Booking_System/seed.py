"""Demo data so the prototype can be explored immediately after first run.

Creates the four user roles, three doctors with weekly schedules, a few
patients and a handful of appointments in different states.
"""
from datetime import date, datetime, time, timedelta

from extensions import db
from models import Appointment, User
from services import add_doctor, register_patient


def ensure_seed_data():
    if User.query.count() > 0:
        return

    admin = User(username="admin", role="admin", email="admin@clinic.test")
    admin.set_password("admin@123")
    reception = User(username="reception", role="receptionist", email="reception@clinic.test")
    reception.set_password("reception@123")
    db.session.add_all([admin, reception])
    db.session.commit()

    dr_sharma = add_doctor(
        name="Arun Sharma",
        specialization="General Medicine",
        fee=300,
        qualification="MBBS, MD",
        room_no="R-01",
        registration_no="REG1001",
        email="arun.sharma@clinic.test",
        schedules=[(d, time(9, 0), time(13, 0), 15) for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")]
        + [(d, time(14, 0), time(17, 0), 15) for d in ("Mon", "Tue", "Wed", "Thu", "Fri")],
    )
    dr_rao = add_doctor(
        name="Priya Rao",
        specialization="Cardiology",
        fee=600,
        qualification="MBBS, DM",
        room_no="R-02",
        registration_no="REG1002",
        email="priya.rao@clinic.test",
        schedules=[(d, time(10, 0), time(13, 0), 15) for d in ("Mon", "Wed", "Fri")],
    )
    dr_iyer = add_doctor(
        name="Meera Iyer",
        specialization="Dermatology",
        fee=450,
        qualification="MBBS, MD",
        room_no="R-03",
        registration_no="REG1003",
        email="meera.iyer@clinic.test",
        schedules=[(d, time(15, 0), time(18, 0), 15) for d in ("Tue", "Thu", "Sat")],
    )

    ravi = register_patient("Ravi Kumar", "9876500001", date(1992, 5, 14), "M", "Guntur")
    sneha = register_patient("Sneha Reddy", "9876500002", date(1988, 11, 2), "F", "Vijayawada")

    patient_login = User(username="ravi", role="patient", email="ravi@clinic.test")
    patient_login.set_password("patient@123")
    db.session.add(patient_login)
    db.session.commit()
    ravi.user_id = patient_login.user_id
    db.session.commit()

    today = date.today()
    demo_appointments = [
        ("A7001", ravi, dr_sharma, today, time(9, 0), 1, "Booked", 0, None),
        ("A7002", sneha, dr_sharma, today, time(9, 15), 2, "Waiting", 300, datetime.now()),
        ("A7003", ravi, dr_rao, today, time(10, 0), 1, "Completed", 600, datetime.now()),
        ("A7004", ravi, dr_iyer, today - timedelta(days=3), time(15, 0), 1, "No-show", 0, None),
        ("A7005", sneha, dr_rao, today - timedelta(days=2), time(10, 15), 1, "Cancelled", 0, None),
    ]
    for appt_id, patient, doctor, appt_date, slot, token, status, fee, checked in demo_appointments:
        db.session.add(
            Appointment(
                appointment_id=appt_id,
                patient_id=patient.patient_id,
                doctor_id=doctor.doctor_id,
                appt_date=appt_date,
                slot_time=slot,
                token_no=token,
                status=status,
                booked_by=reception.user_id,
                fee_paid=fee,
                checked_in_at=checked,
            )
        )
    db.session.commit()
