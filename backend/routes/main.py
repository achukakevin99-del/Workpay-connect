"""Public pages, contact form and the role dashboards."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import db
import security as s
from routes.payments import summary

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    return render_template("index.html")


@bp.route("/about")
def about():
    return render_template("about.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        try:
            values = [s.text("name", "Name", 120), s.email(), s.text("message", "Message", 2000)]
        except s.Invalid as e:
            flash(str(e), "danger")
        else:
            db.execute("INSERT INTO reported_issues (name,email,message) VALUES (%s,%s,%s)", values)
            flash("Thank you. Your message has been saved for the administrator.", "success")
            return redirect(url_for("main.contact"))
    return render_template("contact.html")


@bp.route("/dashboard")
@s.login_required()
def dashboard():
    return redirect(url_for({"admin": "admin.home", "employer": "main.employer",
                             "jobseeker": "main.jobseeker"}[g.user["role"]]))


def notices():
    return db.query("SELECT * FROM notifications WHERE user_id=%s AND is_read=0 ORDER BY id DESC",
                    [g.user["id"]])


@bp.route("/dashboard/employer")
@s.login_required("employer")
def employer():
    from routes.compliance import employer_id, reminders
    staff = db.query("SELECT e.*, c.status AS contract_status FROM employees e "
                     "LEFT JOIN employment_contracts c ON c.employee_id=e.id "
                     "WHERE e.employer_id=%s ORDER BY e.id DESC", [employer_id()])
    return render_template("employer.html", staff=staff, reminders=reminders(),
                           stats=summary(), notices=notices())


@bp.route("/dashboard/job-seeker")
@s.login_required("jobseeker")
def jobseeker():
    return render_template("jobseeker.html", stats=summary(), notices=notices())


@bp.post("/notifications/<int:note_id>/read")
@s.login_required()
def mark_read(note_id):
    if not db.one("SELECT id FROM notifications WHERE id=%s AND user_id=%s", [note_id, g.user["id"]]):
        abort(404)
    db.execute("UPDATE notifications SET is_read=1 WHERE id=%s", [note_id])
    return redirect(url_for("main.dashboard"))
