"""Database models for the Clinic Appointment Booking System.

Tables mirror the database design in the report (Section 5.4):
users, doctors, doctor_schedules, patients and appointments.
"""
from datetime import datetime

from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db

ROLES = ("patient", "receptionist", "doctor", "admin")
GENDERS = ("M", "F", "Other")
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
STATUSES = ("Booked", "Waiting", "In Consultation", "Completed", "Cancelled", "No-show")


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    @property
    def display_name(self):
        return self.username


class Doctor(db.Model):
    __tablename__ = "doctors"

    doctor_id = db.Column(db.String(10), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(60), nullable=False)
    qualification = db.Column(db.String(60))
    registration_no = db.Column(db.String(30), unique=True)
    consultation_fee = db.Column(db.Numeric(8, 2), nullable=False, default=0)
    room_no = db.Column(db.String(10))
    active = db.Column(db.Boolean, nullable=False, default=True)

    user = db.relationship("User")
    schedules = db.relationship(
        "DoctorSchedule", back_populates="doctor", cascade="all, delete-orphan"
    )
    appointments = db.relationship("Appointment", back_populates="doctor")


class DoctorSchedule(db.Model):
    __tablename__ = "doctor_schedules"

    schedule_id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(
        db.String(10), db.ForeignKey("doctors.doctor_id"), nullable=False
    )
    day_of_week = db.Column(db.String(3), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    slot_minutes = db.Column(db.Integer, nullable=False, default=15)

    doctor = db.relationship("Doctor", back_populates="schedules")


class Patient(db.Model):
    __tablename__ = "patients"

    patient_id = db.Column(db.String(10), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    name = db.Column(db.String(100), nullable=False)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(10))
    mobile = db.Column(db.String(15), unique=True, nullable=False)
    address = db.Column(db.String(200))
    registered_on = db.Column(db.Date, nullable=False, default=lambda: datetime.now().date())

    user = db.relationship("User")
    appointments = db.relationship("Appointment", back_populates="patient")

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = datetime.now().date()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )


class Appointment(db.Model):
    __tablename__ = "appointments"

    appointment_id = db.Column(db.String(10), primary_key=True)
    patient_id = db.Column(
        db.String(10), db.ForeignKey("patients.patient_id"), nullable=False
    )
    doctor_id = db.Column(
        db.String(10), db.ForeignKey("doctors.doctor_id"), nullable=False
    )
    appt_date = db.Column(db.Date, nullable=False)
    slot_time = db.Column(db.Time, nullable=False)
    token_no = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Booked")
    booked_by = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    fee_paid = db.Column(db.Numeric(8, 2), default=0)
    checked_in_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)

    patient = db.relationship("Patient", back_populates="appointments")
    doctor = db.relationship("Doctor", back_populates="appointments")
    booked_by_user = db.relationship("User", foreign_keys=[booked_by])

    @property
    def slot_datetime(self):
        return datetime.combine(self.appt_date, self.slot_time)
