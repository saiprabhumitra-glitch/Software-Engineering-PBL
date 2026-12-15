"""Login, logout and role-based dashboard routing (FR01)."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from auth_utils import current_user, login_required
from models import User

bp = Blueprint("auth", __name__)

ROLE_HOME = {
    "patient": "patient.dashboard",
    "receptionist": "reception.dashboard",
    "doctor": "doctor.dashboard",
    "admin": "admin.dashboard",
}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.user_id
            flash(f"Welcome, {user.username}.", "success")
            return redirect(request.args.get("next") or url_for("auth.dashboard"))
        flash("Invalid user ID or password.", "danger")

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    return redirect(url_for(ROLE_HOME[user.role]))
