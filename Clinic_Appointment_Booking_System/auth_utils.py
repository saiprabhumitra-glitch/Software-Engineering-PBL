"""Session helpers and role-based access control (FR01, FR10 test case TC10)."""
from functools import wraps

from flask import flash, redirect, request, session, url_for

from extensions import db
from models import User


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def login_required(view):
    @wraps(view)
    def inner(*args, **kwargs):
        if not current_user():
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return inner


def role_required(*roles):
    """Allow only the given roles; others are sent back to their dashboard."""

    def decorator(view):
        @wraps(view)
        def inner(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("auth.login", next=request.path))
            if roles and user.role not in roles:
                flash("Access denied for your role.", "danger")
                return redirect(url_for("auth.dashboard"))
            return view(*args, **kwargs)

        return inner

    return decorator
