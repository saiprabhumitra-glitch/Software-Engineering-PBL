"""Administrator panel: manage doctors/schedules and generate reports (FR03, FR13)."""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth_utils import role_required
from extensions import db
from models import DAYS, Appointment, Doctor, Patient
from services import ClinicError, add_doctor, daily_report, doctor_report, no_show_report

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@role_required("admin")
def dashboard():
    today = date.today()
    _, summary = daily_report(today)
    return render_template(
        "admin_dashboard.html",
        doctors=Doctor.query.order_by(Doctor.name).all(),
        doctor_count=Doctor.query.count(),
        patient_count=Patient.query.count(),
        today_count=Appointment.query.filter_by(appt_date=today).count(),
        summary=summary,
        today=today,
    )


@bp.route("/doctors")
@role_required("admin")
def doctors():
    return render_template(
        "doctors_list.html", doctors=Doctor.query.order_by(Doctor.name).all()
    )


@bp.route("/doctors/new", methods=["GET", "POST"])
@role_required("admin")
def new_doctor():
    if request.method == "POST":
        try:
            days = request.form.getlist("days")
            start = datetime.strptime(request.form.get("start_time", "09:00"), "%H:%M").time()
            end = datetime.strptime(request.form.get("end_time", "17:00"), "%H:%M").time()
            minutes = int(request.form.get("slot_minutes") or 15)
            if end <= start:
                raise ClinicError("End time must be after the start time.")
            doctor = add_doctor(
                name=request.form.get("name", "").strip(),
                specialization=request.form.get("specialization", "").strip(),
                fee=float(request.form.get("consultation_fee") or 0),
                qualification=request.form.get("qualification", "").strip() or None,
                room_no=request.form.get("room_no", "").strip() or None,
                registration_no=request.form.get("registration_no", "").strip() or None,
                email=request.form.get("email", "").strip() or None,
                schedules=[(d, start, end, minutes) for d in days],
            )
            flash(f"Doctor {doctor.name} added ({doctor.doctor_id}).", "success")
            return redirect(url_for("admin.doctors"))
        except (ClinicError, ValueError) as exc:
            flash(str(exc), "danger")
    return render_template("add_doctor.html", days=DAYS)


@bp.route("/reports")
@role_required("admin")
def reports():
    date_value = request.args.get("date")
    try:
        on_date = datetime.strptime(date_value, "%Y-%m-%d").date() if date_value else date.today()
    except ValueError:
        on_date = date.today()

    appts, summary = daily_report(on_date)
    rows = doctor_report(on_date.year, on_date.month)
    return render_template(
        "reports.html",
        on_date=on_date,
        appts=appts,
        summary=summary,
        rows=rows,
        no_shows=no_show_report(7),
    )
