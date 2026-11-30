"""Registration, login and logout."""
import time

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db
import security as s

bp = Blueprint("auth", __name__)
FAILED = {}  # (ip, email) -> times of failed logins; resets when the server restarts
DUMMY_HASH = generate_password_hash("not-a-real-password")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            name = s.text("full_name", "Full name", 120)
            address = s.email()
            role = s.choice("role", "account type", ["employer", "jobseeker"])
            password = request.form.get("password", "")
            if not 8 <= len(password) <= 128 or password.isalpha() or password.isdigit():
                raise s.Invalid("Password needs 8 to 128 characters, mixing letters with numbers or symbols.")
            if password != request.form.get("confirm", ""):
                raise s.Invalid("The passwords do not match.")
            organisation = s.text("organisation", "Organisation name", required=role == "employer")
            if db.one("SELECT id FROM users WHERE email=%s", [address]):
                raise s.Invalid("That email is already registered.")
        except s.Invalid as e:
            flash(str(e), "danger")
        else:
            uid = db.execute("INSERT INTO users (full_name,email,password_hash,role) VALUES (%s,%s,%s,%s)",
                             [name, address, generate_password_hash(password), role])
            if role == "employer":
                db.execute("INSERT INTO employers (user_id,organisation_name) VALUES (%s,%s)", [uid, organisation])
            else:
                db.execute("INSERT INTO job_seekers (user_id) VALUES (%s)", [uid])
            s.log("Registered", uid)
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        address = request.form.get("email", "").strip().lower()
        key = (request.remote_addr, address)
        recent = [t for t in FAILED.get(key, []) if time.time() - t < 900]
        if len(recent) >= 5:
            flash("Too many failed attempts. Try again in 15 minutes.", "danger")
            return render_template("login.html"), 429
        user = db.one("SELECT * FROM users WHERE email=%s", [address])
        ok = check_password_hash(user["password_hash"] if user else DUMMY_HASH,
                                 request.form.get("password", ""))
        if user and ok and user["is_active"]:
            FAILED.pop(key, None)
            session.clear()
            session.permanent = True
            session["user_id"] = user["id"]
            s.log("Logged in", user["id"])
            return redirect(url_for("main.dashboard"))
        FAILED[key] = recent + [time.time()]
        s.log("Failed login")
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")


@bp.post("/logout")
def logout():
    if g.user:
        s.log("Logged out")
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("main.home"))
