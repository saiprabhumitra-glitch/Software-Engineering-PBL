"""Reception desk: register patients, book, check-in and mark no-shows (FR02, FR06, FR09, FR10)."""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth_utils import current_user, role_required
from extensions import db
from models import Appointment, Doctor, Patient
from services import (
    ClinicError,
    book_appointment,
    check_in,
    daily_report,
    generate_slots,
    mark_no_show,
    register_patient,
    search_doctors,
)

bp = Blueprint("reception", __name__, url_prefix="/reception")


def _parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def _parse_time(value):
    return datetime.strptime(value, "%H:%M").time()


@bp.route("/")
@role_required("receptionist")
def dashboard():
    today = date.today()
    appts, summary = daily_report(today)
    return render_template(
        "reception_dashboard.html",
        appts=appts,
        summary=summary,
        today=today,
        doctors=Doctor.query.filter_by(active=True).order_by(Doctor.name).all(),
    )


@bp.route("/patients")
@role_required("receptionist")
def patients():
    term = request.args.get("q", "").strip()
    query = Patient.query
    if term:
        like = f"%{term}%"
        query = query.filter(db.or_(Patient.name.ilike(like), Patient.mobile.ilike(like)))
    return render_template(
        "patients_list.html", patients=query.order_by(Patient.name).all(), q=term
    )


@bp.route("/patients/new", methods=["GET", "POST"])
@role_required("receptionist")
def new_patient():
    if request.method == "POST":
        try:
            dob = request.form.get("date_of_birth") or None
            dob = datetime.strptime(dob, "%Y-%m-%d").date() if dob else None
            patient = register_patient(
                name=request.form.get("name", "").strip(),
                mobile=request.form.get("mobile", "").strip(),
                date_of_birth=dob,
                gender=request.form.get("gender") or None,
                address=request.form.get("address", "").strip() or None,
            )
            flash(f"Patient {patient.patient_id} registered.", "success")
            return redirect(url_for("reception.patients"))
        except (ClinicError, ValueError) as exc:
            flash(str(exc), "danger")
    return render_template("register_patient.html")


@bp.route("/book", methods=["GET", "POST"])
@role_required("receptionist")
def book():
    if request.method == "POST":
        try:
            patient = db.session.get(Patient, request.form.get("patient_id"))
            doctor = db.session.get(Doctor, request.form.get("doctor_id"))
            if not patient:
                raise ClinicError("Please select a registered patient.")
            on_date = _parse_date(request.form.get("date"))
            slot_time = _parse_time(request.form.get("slot_time"))
            appt = book_appointment(patient, doctor, on_date, slot_time, current_user())
            flash(f"Appointment booked. Token number {appt.token_no}.", "success")
            return redirect(url_for("reception.dashboard"))
        except (ClinicError, ValueError, TypeError) as exc:
            flash(str(exc), "danger")

    doctors = search_doctors(request.args.get("q", ""))
    patients = Patient.query.order_by(Patient.name).all()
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
    return render_template(
        "reception_book.html",
        doctors=doctors,
        patients=patients,
        selected_doctor=selected_doctor,
        selected_date=selected_date,
        slots=slots,
        q=request.args.get("q", ""),
    )


@bp.route("/checkin/<appointment_id>", methods=["POST"])
@role_required("receptionist")
def checkin(appointment_id):
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        flash("Appointment not found.", "danger")
        return redirect(url_for("reception.dashboard"))
    fee = request.form.get("fee_paid")
    try:
        check_in(appt, float(fee) if fee else None)
        flash(f"{appt.patient.name} checked in. Token {appt.token_no}.", "success")
    except ClinicError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("reception.dashboard"))


@bp.route("/noshow/<appointment_id>", methods=["POST"])
@role_required("receptionist")
def noshow(appointment_id):
    appt = db.session.get(Appointment, appointment_id)
    if not appt:
        flash("Appointment not found.", "danger")
        return redirect(url_for("reception.dashboard"))
    try:
        mark_no_show(appt)
        flash("Appointment marked as No-show.", "success")
    except ClinicError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("reception.dashboard"))
