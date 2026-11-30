"""Administrator tools. Admins see account and billing summaries, not employee files."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

import db
import security as s

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@s.login_required("admin")
def home():
    count = lambda table: db.one(f"SELECT COUNT(*) AS n FROM {table}")["n"]  # fixed names only
    stats = {label: count(table) for label, table in [
        ("Users", "users"), ("Employee records", "employees"), ("Invoices", "invoices"),
        ("Payments recorded", "payments"), ("Chat messages", "chatbot_messages")]}
    return render_template(
        "admin.html", stats=stats,
        users=db.query("SELECT id,full_name,email,role,is_active,created_at FROM users ORDER BY id"),
        issues=db.query("SELECT * FROM reported_issues ORDER BY status, id DESC"),
        invoices=db.query("SELECT i.invoice_number,i.total,i.status,i.due_date,u.full_name AS owner "
                          "FROM invoices i JOIN users u ON u.id=i.user_id ORDER BY i.id DESC LIMIT 100"),
        payments=db.query("SELECT p.amount,p.method,p.paid_on,i.invoice_number FROM payments p "
                          "JOIN invoices i ON i.id=p.invoice_id ORDER BY p.id DESC LIMIT 100"),
        sources=db.query("SELECT * FROM knowledge_sources ORDER BY id"),
        logs=db.query("SELECT l.*, u.email FROM admin_logs l LEFT JOIN users u ON u.id=l.user_id "
                      "ORDER BY l.id DESC LIMIT 100"))


@bp.post("/users/<int:user_id>/toggle")
@s.login_required("admin")
def toggle_user(user_id):
    if user_id == g.user["id"]:
        flash("You cannot deactivate your own account.", "danger")
    else:
        db.execute("UPDATE users SET is_active=1-is_active WHERE id=%s", [user_id])
        s.log(f"Changed active state of user {user_id}")
    return redirect(url_for("admin.home"))


@bp.post("/issues/<int:issue_id>/resolve")
@s.login_required("admin")
def resolve(issue_id):
    db.execute("UPDATE reported_issues SET status='Resolved' WHERE id=%s", [issue_id])
    # Tell the reporter, if they have an account under the same email
    row = db.one("SELECT u.id FROM reported_issues r JOIN users u ON u.email=r.email WHERE r.id=%s", [issue_id])
    if row:
        db.execute("INSERT INTO notifications (user_id,message) VALUES (%s,%s)",
                   [row["id"], "An administrator marked your reported issue as resolved."])
    s.log(f"Resolved issue {issue_id}")
    return redirect(url_for("admin.home"))


@bp.post("/sources/<int:source_id>")
@s.login_required("admin")
def update_source(source_id):
    try:
        url = s.text("url", "URL", 300)
        if not url.startswith("https://"):
            raise s.Invalid("The source URL must start with https://")
        values = [s.text("title", "Title", 200), url, s.iso_date("last_checked", "Last checked"),
                  1 if request.form.get("is_active") else 0, source_id]
    except s.Invalid as e:
        flash(str(e), "danger")
    else:
        db.execute("UPDATE knowledge_sources SET title=%s,url=%s,last_checked=%s,is_active=%s WHERE id=%s", values)
        s.log(f"Updated source {source_id}")
        flash("Source updated.", "success")
    return redirect(url_for("admin.home"))
