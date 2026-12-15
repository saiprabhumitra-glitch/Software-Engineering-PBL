"""Application factory for the Clinic Appointment Booking System."""
from flask import Flask, redirect, url_for

from config import Config
from extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    from auth_utils import current_user
    from blueprints.admin import bp as admin_bp
    from blueprints.auth import bp as auth_bp
    from blueprints.doctor import bp as doctor_bp
    from blueprints.patient import bp as patient_bp
    from blueprints.reception import bp as reception_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(reception_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_user():
        return {"current_user": current_user()}

    @app.route("/")
    def index():
        return redirect(url_for("auth.dashboard"))

    @app.template_filter("inr")
    def inr(value):
        return f"Rs. {float(value or 0):,.2f}"

    @app.template_filter("h12")
    def h12(value):
        return value.strftime("%I:%M %p") if value else ""

    return app
