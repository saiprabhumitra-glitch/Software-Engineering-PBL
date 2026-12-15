"""Doctor dashboard: today's queue and consultation status updates (FR08, FR11)."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from auth_utils import current_user, role_required
from extensions import db
from models import Appointment, Doctor
from services import ClinicError, update_consultation_status

bp = Blueprint("doctor", __name__, url_prefix="/doctor")


def _profile(user):
    return Doctor.query.filter_by(user_id=user.user_id).first()


@bp.route("/")
@role_required("doctor")
def dashboard():
    doctor = _profile(current_user())
    if not doctor:
        flash("No doctor profile is linked to this account.", "warning")
        return render_template("doctor_dashboard.html", doctor=None, appts=[], today=date.today())
    today = date.today()
    appts = (
        Appointment.query.filter_by(doctor_id=doctor.doctor_id, appt_date=today)
        .order_by(Appointment.slot_time)
        .all()
    )
    return render_template(
        "doctor_dashboard.html", doctor=doctor, appts=appts, today=today
    )


@bp.route("/status/<appointment_id>", methods=["POST"])
@role_required("doctor")
def status(appointment_id):
    doctor = _profile(current_user())
    appt = db.session.get(Appointment, appointment_id)
    if not appt or not doctor or appt.doctor_id != doctor.doctor_id:
        flash("Appointment not found.", "danger")
        return redirect(url_for("doctor.dashboard"))
    try:
        update_consultation_status(appt, request.form.get("status"))
        flash("Consultation status updated.", "success")
    except ClinicError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("doctor.dashboard"))
