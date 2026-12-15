"""Application configuration.

By default the app runs on SQLite so it starts instantly for a demo. To use
MySQL 8.0 exactly as described in the report, set the DATABASE_URL environment
variable, for example:

    set DATABASE_URL=mysql+pymysql://root:password@localhost/clinic_db
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "cabs-dev-secret-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "clinic.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Clinic rules (configurable by the Administrator, Section 3.4)
    SLOT_MINUTES_DEFAULT = 15
    BOOKING_WINDOW_DAYS = 30
    CANCEL_MIN_HOURS = 2
    NO_SHOW_GRACE_MINUTES = 15
