"""CSRF protection, sessions, role checks, validation and activity logs."""
import re
import secrets
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import abort, flash, g, redirect, request, session, url_for

import db


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
            abort(400, "Your form expired. Go back, refresh the page and try again.")


def load_user():
    g.user = None
    if session.get("user_id"):
        g.user = db.one("SELECT id,full_name,email,role,is_active FROM users WHERE id=%s",
                        [session["user_id"]])
        if not g.user or not g.user["is_active"]:
            session.clear()
            g.user = None


def login_required(*roles):
    def wrap(view):
        @wraps(view)
        def inner(*args, **kwargs):
            if not g.user:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))
            if roles and g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return inner
    return wrap


def log(action, user_id=None):
    uid = user_id or (g.user["id"] if g.get("user") else None)
    db.execute("INSERT INTO admin_logs (user_id,action,ip_address) VALUES (%s,%s,%s)",
               [uid, action[:200], request.remote_addr])


class Invalid(ValueError):
    """Raised for bad form input; the message is shown to the user."""


def text(name, label, limit=150, required=True):
    value = request.form.get(name, "").strip()
    if required and not value:
        raise Invalid(f"{label} is required.")
    if len(value) > limit:
        raise Invalid(f"{label} must be {limit} characters or fewer.")
    return value


def email(name="email"):
    value = text(name, "Email", 190).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise Invalid("Enter a valid email address.")
    return value


def number(value, label, minimum="0", maximum="999999999"):
    try:
        n = Decimal(str(value).strip())
        if not n.is_finite() or not Decimal(minimum) <= n <= Decimal(maximum):
            raise Invalid(f"{label} must be between {minimum} and {maximum}.")
    except InvalidOperation:
        raise Invalid(f"{label} must be a number.")
    return n.quantize(Decimal("0.01"))


def iso_date(name, label, required=True):
    value = request.form.get(name, "").strip()
    if not value and not required:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise Invalid(f"{label} must be a valid date.")


def choice(name, label, options):
    value = request.form.get(name, "")
    if value not in options:
        raise Invalid(f"Choose a valid {label}.")
    return value
