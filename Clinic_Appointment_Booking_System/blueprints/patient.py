"""Patient portal: dashboard, book, cancel and reschedule (FR04-FR08)."""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth_utils import current_user, role_required
from extensions import db
from models import Appointment, Doctor
from services import (
    ClinicError,
    book_appointment,
    cancel_appointment,
    generate_slots,
    get_patient_for_user,
    reschedule_appointment,
    search_doctors,
)

bp = Blueprint("patient", __name__, url_prefix="/patient")


def _parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def _parse_time(value):
    return datetime.strptime(value, "%H:%M").time()


@bp.route("/")
@role_required("patient")
def dashboard():
    patient = get_patient_for_user(current_user())
    if not patient:
        flash("No patient profile is linked to this account.", "warning")
        return render_template("patient_dashboard.html", patient=None, upcoming=[], past=[])

    today = date.today()
    appts = (
        Appointment.query.filter_by(patient_id=patient.patient_id)
        .order_by(Appointment.appt_date, Appointment.slot_time)
        .all()
    )
    upcoming = [
        a
        for a in appts
        if a.appt_date >= today and a.status in ("Booked", "Waiting", "In Consultation")
    ]
    past = [a for a in appts if a not in upcoming]
    return render_template(
        "patient_dashboard.html", patient=patient, upcoming=upcoming, past=past
    )


def _slot_context():
    """Build the doctor list and (optional) slot grid for the booking screens."""
    selected_doctor = None
    selected_date = None
    slots = []
    doctor_id = request.args.get("doctor_id")
    date_value = request.args.get("date")
    if doctor_id and date_value:
        selected_doctor = db.session.get(Doctor, doctor_id)
        try:
            selected_date = _parse_date(date_value)
        except ValueError:
            selected_date = None
        if selected_doctor and selected_date:
            slots = generate_slots(selected_doctor, selected_date)
    return search_doctors(request.args.get("q", "")), selected_doctor, selected_date, slots


@bp.route("/book", methods=["GET", "POST"])
@role_required("patient")
def book():
    patient = get_patient_for_user(current_user())
    if not patient:
        flash("No patient profile is linked to this account.", "warning")
        return redirect(url_for("patient.dashboard"))

    if request.method == "POST":
        try:
            doctor = db.session.get(Doctor, request.form.get("doctor_id"))
            on_date = _parse_date(request.form.get("date"))
            slot_time = _parse_time(request.form.get("slot_time"))
            appt = book_appointment(patient, doctor, on_date, slot_time, current_user())
            flash(f"Appointment booked. Token number {appt.token_no}.", "success")
            return redirect(url_for("patient.dashboard"))
        except (ClinicError, ValueError, TypeError) as exc:
            flash(str(exc), "danger")

    doctors, selected_doctor, selected_date, slots = _slot_context()
    return render_template(
        "patient_book.html",
        doctors=doctors,
        selected_doctor=selected_doctor,
        selected_date=selected_date,
        slots=slots,
        q=request.args.get("q", ""),
        form_action=url_for("patient.book"),
    )


@bp.route("/reschedule/<appointment_id>", methods=["GET", "POST"])
@role_required("patient")
def reschedule(appointment_id):
    patient = get_patient_for_user(current_user())
    appt = db.session.get(Appointment, appointment_id)
    if not patient or not appt or appt.patient_id != patient.patient_id:
        flash("Appointment not found.", "danger")
        return redirect(url_for("patient.dashboard"))

    if request.method == "POST":
        try:
            on_date = _parse_date(request.form.get("date"))
            slot_time = _parse_time(request.form.get("slot_time"))
            new_appt = reschedule_appointment(appt, on_date, slot_time)
            flash(f"Appointment rescheduled. New token number {new_appt.token_no}.", "success")
            return redirect(url_for("patient.dashboard"))
        except (ClinicError, ValueError, TypeError) as exc:
            flash(str(exc), "danger")

    doctors = [appt.doctor]
    selected_doctor = appt.doctor
    date_value = request.args.get("date") or request.form.get("date")
    try:
        selected_date = _parse_date(date_value) if date_value else appt.appt_date
    except ValueError:
        selected_date = appt.appt_date
    slots = generate_slots(selected_doctor, selected_date)
    return render_template(
        "patient_book.html",
        doctors=doctors,
        selected_doctor=selected_doctor,
        selected_date=selected_date,
        slots=slots,
        q="",
        form_action=url_for("patient.reschedule", appointment_id=appt.appointment_id),
        reschedule_appt=appt,
    )


@bp.route("/cancel/<appointment_id>", methods=["POST"])
@role_required("patient")
def cancel(appointment_id):
    patient = get_patient_for_user(current_user())
    appt = db.session.get(Appointment, appointment_id)
    if not patient or not appt or appt.patient_id != patient.patient_id:
        flash("Appointment not found.", "danger")
        return redirect(url_for("patient.dashboard"))
    try:
        cancel_appointment(appt)
        flash("Appointment cancelled and the slot released.", "success")
    except ClinicError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("patient.dashboard"))
