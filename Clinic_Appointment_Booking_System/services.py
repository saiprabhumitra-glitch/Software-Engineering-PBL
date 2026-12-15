"""Business logic for the Clinic Appointment Booking System.

This module contains the rules from the report (Sections 3.4, 6 and 10):
slot generation, booking with double-booking prevention, cancellation /
rescheduling, check-in, no-show detection and report generation.
"""
from calendar import monthrange
from datetime import date, datetime, time, timedelta
from threading import Lock

from sqlalchemy import func

from extensions import db
from models import Appointment, Doctor, DoctorSchedule, Patient, User

# A slot is considered occupied while the appointment is in one of these states.
ACTIVE_STATUSES = ("Booked", "Waiting", "In Consultation", "Completed")

# Serialises the final slot check so two confirmations can never take the same slot.
_BOOK_LOCK = Lock()


class ClinicError(Exception):
    """Raised when a clinic rule is violated."""


def _now():
    return datetime.now()


def next_id(model, field_name, prefix, start):
    """Return the next readable ID such as D101, P3001 or A7001."""
    field = getattr(model, field_name)
    numbers = []
    for (value,) in db.session.query(field).all():
        if value and value.startswith(prefix):
            try:
                numbers.append(int(value[len(prefix):]))
            except ValueError:
                continue
    return f"{prefix}{max(numbers) + 1 if numbers else start}"


def notify(patient, message):
    """Stand-in for the SMS / e-mail gateway (FR12).

    A production deployment would call the SMS gateway and the SMTP server
    here. For the prototype the notification is printed to the console.
    """
    print(f"[NOTIFY] to {patient.mobile}: {message}")


# --------------------------------------------------------------------------- #
# Doctor search and slot availability (FR04, FR05)
# --------------------------------------------------------------------------- #
def search_doctors(term=""):
    term = (term or "").strip().lower()
    query = Doctor.query.filter_by(active=True)
    if term:
        like = f"%{term}%"
        query = query.filter(
            db.or_(Doctor.name.ilike(like), Doctor.specialization.ilike(like))
        )
    return query.order_by(Doctor.name).all()


def generate_slots(doctor, on_date):
    """Return every 15-minute slot of a doctor for a date, with free/booked flags."""
    if not doctor.active:
        return []
    weekday = on_date.strftime("%a")  # Mon .. Sun, matches DoctorSchedule.day_of_week
    schedules = [s for s in doctor.schedules if s.day_of_week == weekday]
    taken = {
        a.slot_time
        for a in Appointment.query.filter_by(
            doctor_id=doctor.doctor_id, appt_date=on_date
        )
        .filter(Appointment.status.in_(ACTIVE_STATUSES))
        .all()
    }
    now = _now()
    slots = []
    for sched in schedules:
        cursor = datetime.combine(on_date, sched.start_time)
        closing = datetime.combine(on_date, sched.end_time)
        step = timedelta(minutes=sched.slot_minutes or 15)
        while cursor + step <= closing:
            slot_time = cursor.time()
            free = slot_time not in taken
            if on_date == now.date() and cursor <= now:
                free = False  # past time slots cannot be booked
            slots.append(
                {"time": slot_time, "label": cursor.strftime("%I:%M %p"), "free": free}
            )
            cursor += step
    return slots


# --------------------------------------------------------------------------- #
# Appointment booking (FR06)
# --------------------------------------------------------------------------- #
def book_appointment(patient, doctor, on_date, slot_time, booked_by_user=None):
    today = _now().date()
    if on_date < today:
        raise ClinicError("The selected date is in the past.")
    if on_date > today + timedelta(days=30):
        raise ClinicError("Bookings are allowed only up to 30 days in advance.")
    if not doctor.active:
        raise ClinicError("This doctor is not available for booking.")

    clash = (
        Appointment.query.filter_by(
            patient_id=patient.patient_id, doctor_id=doctor.doctor_id, appt_date=on_date
        )
        .filter(Appointment.status.in_(ACTIVE_STATUSES))
        .first()
    )
    if clash:
        raise ClinicError(
            "The patient already has an active appointment with this doctor on that day."
        )

    with _BOOK_LOCK:
        # Re-check the slot at the moment of confirmation (FR06 / consistency rule).
        already = (
            Appointment.query.filter_by(
                doctor_id=doctor.doctor_id, appt_date=on_date, slot_time=slot_time
            )
            .filter(Appointment.status.in_(ACTIVE_STATUSES))
            .first()
        )
        if already:
            raise ClinicError("That slot is no longer available. Please choose another slot.")

        free = {s["time"] for s in generate_slots(doctor, on_date) if s["free"]}
        if slot_time not in free:
            raise ClinicError("The selected slot is not a valid free slot for this doctor.")

        token = (
            db.session.query(func.count(Appointment.appointment_id))
            .filter_by(doctor_id=doctor.doctor_id, appt_date=on_date)
            .scalar()
        ) + 1

        appt = Appointment(
            appointment_id=next_id(Appointment, "appointment_id", "A", 7001),
            patient_id=patient.patient_id,
            doctor_id=doctor.doctor_id,
            appt_date=on_date,
            slot_time=slot_time,
            token_no=token,
            status="Booked",
            booked_by=booked_by_user.user_id if booked_by_user else None,
        )
        db.session.add(appt)
        db.session.commit()

    notify(
        patient,
        f"Appointment confirmed with Dr. {doctor.name} on {on_date} at "
        f"{slot_time.strftime('%I:%M %p')}. Your token number is {token}.",
    )
    return appt


# --------------------------------------------------------------------------- #
# Cancellation and rescheduling (FR07)
# --------------------------------------------------------------------------- #
def cancel_appointment(appt):
    if appt.status in ("Cancelled", "Completed", "No-show"):
        raise ClinicError("This appointment can no longer be cancelled.")
    if appt.slot_datetime - _now() < timedelta(hours=2):
        raise ClinicError("Cancellation is allowed only up to 2 hours before the slot.")
    appt.status = "Cancelled"
    db.session.commit()
    notify(
        appt.patient,
        f"Appointment {appt.appointment_id} on {appt.appt_date} was cancelled and the slot released.",
    )
    return appt


def reschedule_appointment(appt, new_date, new_slot_time):
    if appt.status not in ("Booked", "Waiting"):
        raise ClinicError("Only active appointments can be rescheduled.")
    if appt.slot_datetime - _now() < timedelta(hours=2):
        raise ClinicError("Rescheduling is allowed only up to 2 hours before the slot.")

    old_status = appt.status
    appt.status = "Cancelled"
    db.session.flush()  # release the old slot inside the same transaction
    try:
        new_appt = book_appointment(
            appt.patient, appt.doctor, new_date, new_slot_time, appt.booked_by_user
        )
    except ClinicError:
        appt.status = old_status
        db.session.rollback()
        raise
    return new_appt


# --------------------------------------------------------------------------- #
# Check-in, no-show and consultation status (FR09, FR10, FR11)
# --------------------------------------------------------------------------- #
def check_in(appt, fee_paid=None):
    if appt.status != "Booked":
        raise ClinicError("Only Booked appointments can be checked in.")
    appt.status = "Waiting"
    appt.fee_paid = fee_paid if fee_paid is not None else appt.doctor.consultation_fee
    appt.checked_in_at = _now()
    db.session.commit()


def mark_no_show(appt):
    if appt.status not in ("Booked", "Waiting"):
        raise ClinicError("This appointment cannot be marked as No-show.")
    grace = timedelta(minutes=15)
    if _now() < appt.slot_datetime + grace:
        raise ClinicError("No-show can be marked only 15 minutes after the slot time.")
    appt.status = "No-show"
    db.session.commit()


def update_consultation_status(appt, status):
    if status not in ("In Consultation", "Completed"):
        raise ClinicError("Invalid consultation status.")
    appt.status = status
    db.session.commit()


# --------------------------------------------------------------------------- #
# Patient and doctor management (FR02, FR03)
# --------------------------------------------------------------------------- #
def register_patient(name, mobile, date_of_birth=None, gender=None, address=None, user=None):
    if Patient.query.filter_by(mobile=mobile).first():
        raise ClinicError("A patient with this mobile number already exists.")
    patient = Patient(
        patient_id=next_id(Patient, "patient_id", "P", 3001),
        user_id=user.user_id if user else None,
        name=name,
        date_of_birth=date_of_birth,
        gender=gender,
        mobile=mobile,
        address=address,
        registered_on=_now().date(),
    )
    db.session.add(patient)
    db.session.commit()
    return patient


def add_doctor(
    name,
    specialization,
    fee,
    qualification=None,
    room_no=None,
    registration_no=None,
    email=None,
    schedules=(),
):
    """Create a doctor account plus weekly schedules.

    `schedules` is a list of (day_of_week, start_time, end_time, slot_minutes).
    """
    doctor_id = next_id(Doctor, "doctor_id", "D", 101)

    base = "dr." + "".join(
        ch if (ch.isalnum() or ch == " ") else "" for ch in name.lower()
    ).strip().replace(" ", ".")
    username = base
    suffix = 1
    while User.query.filter_by(username=username).first():
        suffix += 1
        username = f"{base}{suffix}"

    user = User(username=username, role="doctor", email=email)
    user.set_password("doctor@123")
    db.session.add(user)
    db.session.flush()

    doctor = Doctor(
        doctor_id=doctor_id,
        user_id=user.user_id,
        name=name,
        specialization=specialization,
        qualification=qualification,
        registration_no=registration_no or f"REG{doctor_id}",
        consultation_fee=fee,
        room_no=room_no,
        active=True,
    )
    db.session.add(doctor)
    for day, start, end, minutes in schedules:
        db.session.add(
            DoctorSchedule(
                doctor_id=doctor_id,
                day_of_week=day,
                start_time=start,
                end_time=end,
                slot_minutes=minutes,
            )
        )
    db.session.commit()
    return doctor


# --------------------------------------------------------------------------- #
# Reports (FR13)
# --------------------------------------------------------------------------- #
def daily_report(on_date):
    appts = (
        Appointment.query.filter_by(appt_date=on_date)
        .order_by(Appointment.slot_time)
        .all()
    )
    summary = {status: 0 for status in ("Booked", "Waiting", "In Consultation", "Completed", "Cancelled", "No-show")}
    for appt in appts:
        summary[appt.status] = summary.get(appt.status, 0) + 1
    return appts, summary


def doctor_report(year, month):
    """Doctor-wise monthly report with attendance rate and fees collected."""
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])
    rows = []
    for doc in Doctor.query.order_by(Doctor.name).all():
        appts = (
            Appointment.query.filter_by(doctor_id=doc.doctor_id)
            .filter(Appointment.appt_date.between(start, end))
            .all()
        )
        total = len(appts)
        completed = sum(1 for a in appts if a.status == "Completed")
        rows.append(
            {
                "doctor": doc,
                "booked": sum(1 for a in appts if a.status in ACTIVE_STATUSES),
                "completed": completed,
                "cancelled": sum(1 for a in appts if a.status == "Cancelled"),
                "no_show": sum(1 for a in appts if a.status == "No-show"),
                "total": total,
                "attendance": round(completed / total * 100, 1) if total else 0,
                "fees": sum(
                    float(a.fee_paid or 0)
                    for a in appts
                    if a.status in ("Waiting", "In Consultation", "Completed")
                ),
            }
        )
    return rows


def no_show_report(days=7):
    since = _now().date() - timedelta(days=days)
    return (
        Appointment.query.filter(Appointment.appt_date >= since)
        .filter(Appointment.status.in_(("No-show", "Cancelled")))
        .order_by(Appointment.appt_date.desc(), Appointment.slot_time)
        .all()
    )


def get_patient_for_user(user):
    return Patient.query.filter_by(user_id=user.user_id).first()
