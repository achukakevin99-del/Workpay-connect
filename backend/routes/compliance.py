"""Hiring Compliance Copilot. It organises documents; it never decides eligibility."""
import json
import secrets
from datetime import date, timedelta
from pathlib import Path

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template,
                   request, send_file, send_from_directory, url_for)

import db
import pdfs
import security as s

bp = Blueprint("compliance", __name__, url_prefix="/compliance")

TYPES = ["Permanent", "Fixed term", "Casual", "Part time", "Internship"]
ITEM_STATUSES = ["Missing", "Received - not checked", "Checked by employer", "Needs professional confirmation"]
CONTRACT_STATUSES = ["Draft", "Sent", "Signed", "Ended"]
GENERAL = [
    "Copy of national ID or passport",
    "KRA PIN (confirm what registration applies)",
    "Social security and health fund details (confirm current requirements)",
    "Emergency contact and permanent address",
    "Relevant academic or professional certificates",
    "Signed written contract",
]
# Follows the eFNS Class D requirement list (checked 26 November 2026)
FOREIGN = [
    "Confirm the correct permit or pass class with Immigration or an authorized professional",
    "Form 25 (application) and Form 27 (report on employment)",
    "Employer cover letter to the Director of Immigration Services",
    "Valid passport and passport-size photos",
    "Current immigration status and previous permits or passes",
    "Certified certificates and curriculum vitae",
    "Certified English translations of foreign-language documents",
    "Kenyan understudy: name, CV, certificates, contract and contacts",
    "Clearance letter from relevant institutions",
    "Certificate of registration and KRA Tax Compliance Certificate",
]
# (field, label, required)
CONTRACT_FIELDS = [
    ("employer_address", "Employer address", True), ("age", "Employee age", True),
    ("sex", "Employee sex", True), ("permanent_address", "Employee permanent address", True),
    ("job_description", "Job description", True), ("place_of_work", "Place of work", True),
    ("hours", "Hours of work", True), ("pay_interval", "How and when pay is made", True),
    ("leave", "Annual and other leave", True), ("sick_pay", "Sickness and sick pay", True),
    ("pension", "Pension or retirement scheme", False), ("notice", "Termination notice", True),
    ("other", "Other terms (collective agreement, work outside Kenya)", False),
]


def employer_id():
    return db.one("SELECT id FROM employers WHERE user_id=%s", [g.user["id"]])["id"]


def owned_employee(employee_id):
    """Returns the record only if it belongs to the logged-in employer."""
    row = db.one("SELECT * FROM employees WHERE id=%s AND employer_id=%s", [employee_id, employer_id()])
    if not row:
        abort(404)
    return row


def reminders():
    soon, later = [(date.today() + timedelta(days=d)).isoformat() for d in (60, 90)]
    eid, out = employer_id(), []
    for r in db.query("SELECT e.full_name, c.end_date FROM employment_contracts c JOIN employees e "
                      "ON e.id=c.employee_id WHERE e.employer_id=%s AND c.status<>'Ended'", [eid]):
        if r["end_date"] and r["end_date"] <= soon:
            out.append(f"{r['full_name']}: contract end date {r['end_date']}.")
    for r in db.query("SELECT e.full_name, w.expiry_date FROM work_authorizations w JOIN employees e "
                      "ON e.id=w.employee_id WHERE e.employer_id=%s", [eid]):
        if r["expiry_date"] and r["expiry_date"] <= later:
            out.append(f"{r['full_name']}: recorded permit expiry {r['expiry_date']}.")
    for r in db.query("SELECT e.full_name, COUNT(*) AS n FROM compliance_checklists c JOIN employees e "
                      "ON e.id=c.employee_id WHERE e.employer_id=%s AND c.status='Missing' "
                      "GROUP BY e.id, e.full_name", [eid]):
        out.append(f"{r['full_name']}: {r['n']} checklist item(s) missing.")
    return out


@bp.route("/")
def index():
    return render_template("compliance.html")


@bp.route("/employees/new", methods=["GET", "POST"])
@s.login_required("employer")
def new_employee():
    if request.method == "POST":
        try:
            nationality = s.text("nationality", "Nationality", 80)
            foreign = int(s.choice("is_foreign", "citizenship answer", ["0", "1"]))
            kind = s.choice("employment_type", "employment type", TYPES)
            duration = int(s.number(request.form.get("duration_months") or 0, "Duration", maximum="600"))
            if kind == "Fixed term" and duration < 1:
                raise s.Invalid("A fixed term needs a duration in months.")
            extra = s.text("required_documents", "Additional documents", 1000, required=False)
            values = [employer_id(), s.text("full_name", "Employee name", 120),
                      s.text("job_title", "Job title", 120), nationality, foreign, kind,
                      s.iso_date("start_date", "Start date"),
                      str(s.number(request.form.get("salary", ""), "Salary")), duration, extra]
        except s.Invalid as e:
            flash(str(e), "danger")
        else:
            new_id = db.execute(
                "INSERT INTO employees (employer_id,full_name,job_title,nationality,is_foreign,employment_type,"
                "start_date,salary,duration_months,required_documents) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", values)
            items = [("General", i) for i in GENERAL]
            items += [("Work authorization", i) for i in FOREIGN] if foreign else []
            items += [("Additional", i.strip()[:255]) for i in extra.splitlines() if i.strip()]
            for category, item in items:
                db.execute("INSERT INTO compliance_checklists (employee_id,category,item) VALUES (%s,%s,%s)",
                           [new_id, category, item])
            if foreign:
                db.execute("INSERT INTO work_authorizations (employee_id) VALUES (%s)", [new_id])
            db.execute("INSERT INTO notifications (user_id,message) VALUES (%s,%s)",
                       [g.user["id"], f"Checklist created for {values[1]}. Review the missing items."])
            s.log(f"Added employee record {new_id}")
            flash("Employment readiness checklist generated.", "success")
            return redirect(url_for("compliance.employee", employee_id=new_id))
    return render_template("employee_form.html", types=TYPES)


@bp.route("/employees/<int:employee_id>")
@s.login_required("employer")
def employee(employee_id):
    record = owned_employee(employee_id)
    items = db.query("SELECT * FROM compliance_checklists WHERE employee_id=%s ORDER BY id", [employee_id])
    return render_template(
        "employee.html", e=record, items=items, statuses=ITEM_STATUSES,
        contract=db.one("SELECT * FROM employment_contracts WHERE employee_id=%s", [employee_id]),
        permit=db.one("SELECT * FROM work_authorizations WHERE employee_id=%s", [employee_id]),
        docs=db.query("SELECT * FROM documents WHERE employee_id=%s", [employee_id]),
        categories=["General", "Work authorization", "Additional"],
        contract_statuses=CONTRACT_STATUSES)


def back(employee_id):
    return redirect(url_for("compliance.employee", employee_id=employee_id))


@bp.post("/employees/<int:employee_id>/checklist")
@s.login_required("employer")
def save_checklist(employee_id):
    owned_employee(employee_id)
    for row in db.query("SELECT id FROM compliance_checklists WHERE employee_id=%s", [employee_id]):
        value = request.form.get(f"item_{row['id']}")
        if value in ITEM_STATUSES:
            db.execute("UPDATE compliance_checklists SET status=%s WHERE id=%s", [value, row["id"]])
    s.log(f"Updated checklist for employee {employee_id}")
    flash("Checklist saved.", "success")
    return back(employee_id)


@bp.post("/employees/<int:employee_id>/permit")
@s.login_required("employer")
def save_permit(employee_id):
    owned_employee(employee_id)
    try:
        values = [s.text("permit_class", "Permit class", 40, False),
                  s.text("reference_number", "Reference", 80, False),
                  s.iso_date("expiry_date", "Expiry date", False), employee_id]
    except s.Invalid as e:
        flash(str(e), "danger")
    else:
        db.execute("UPDATE work_authorizations SET permit_class=%s, reference_number=%s, expiry_date=%s "
                   "WHERE employee_id=%s", values)
        flash("Permit details recorded. WorkPay Connect has not verified them.", "info")
    return back(employee_id)


@bp.post("/employees/<int:employee_id>/delete")
@s.login_required("employer")
def delete_employee(employee_id):
    owned_employee(employee_id)
    for d in db.query("SELECT stored_name FROM documents WHERE employee_id=%s", [employee_id]):
        (Path(current_app.config["UPLOAD_DIR"]) / d["stored_name"]).unlink(missing_ok=True)
    db.execute("DELETE FROM employees WHERE id=%s", [employee_id])
    s.log(f"Deleted employee record {employee_id}")
    flash("Employee record deleted.", "info")
    return redirect(url_for("main.employer"))


SIGNATURES = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff"}


@bp.post("/employees/<int:employee_id>/documents")
@s.login_required("employer")
def upload(employee_id):
    owned_employee(employee_id)
    file = request.files.get("document")
    suffix = Path(file.filename or "").suffix.lower() if file else ""
    if suffix not in SIGNATURES or not file.stream.read(8).startswith(SIGNATURES[suffix]):
        flash("Upload a genuine PDF, PNG or JPG file (5 MB maximum).", "danger")
        return back(employee_id)
    file.stream.seek(0)
    folder = Path(current_app.config["UPLOAD_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    stored = secrets.token_hex(16) + suffix
    file.save(folder / stored)
    db.execute("INSERT INTO documents (employee_id,original_name,stored_name) VALUES (%s,%s,%s)",
               [employee_id, Path(file.filename).name[-200:], stored])
    s.log(f"Uploaded document for employee {employee_id}")
    flash("Document uploaded. It has not been verified.", "success")
    return back(employee_id)


@bp.route("/documents/<int:document_id>")
@s.login_required("employer")
def download(document_id):
    d = db.one("SELECT d.* FROM documents d JOIN employees e ON e.id=d.employee_id "
               "WHERE d.id=%s AND e.employer_id=%s", [document_id, employer_id()])
    if not d:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_DIR"], d["stored_name"],
                               as_attachment=True, download_name=d["original_name"])


@bp.route("/employees/<int:employee_id>/contract", methods=["GET", "POST"])
@s.login_required("employer")
def contract(employee_id):
    record = owned_employee(employee_id)
    row = db.one("SELECT * FROM employment_contracts WHERE employee_id=%s", [employee_id])
    details = json.loads(row["details"]) if row else {}
    if request.method == "POST":
        try:
            details = {f: s.text(f, label, 1500, required) for f, label, required in CONTRACT_FIELDS}
            end = s.iso_date("end_date", "End date", record["employment_type"] == "Fixed term")
            if end and end <= record["start_date"]:
                raise s.Invalid("The end date must be after the start date.")
        except s.Invalid as e:
            flash(str(e), "danger")
            details = request.form
        else:
            if row:
                db.execute("UPDATE employment_contracts SET details=%s, end_date=%s, status='Draft' "
                           "WHERE employee_id=%s", [json.dumps(details), end, employee_id])
            else:
                db.execute("INSERT INTO employment_contracts (employee_id,details,end_date) VALUES (%s,%s,%s)",
                           [employee_id, json.dumps(details), end])
            s.log(f"Saved contract draft for employee {employee_id}")
            flash("Contract draft saved. Have it reviewed before signing.", "success")
            return back(employee_id)
    return render_template("contract_form.html", e=record, d=details, fields=CONTRACT_FIELDS,
                           end_date=row["end_date"] if row else "")


@bp.post("/employees/<int:employee_id>/contract/status")
@s.login_required("employer")
def contract_status(employee_id):
    owned_employee(employee_id)
    status = request.form.get("status")
    if status in CONTRACT_STATUSES:
        db.execute("UPDATE employment_contracts SET status=%s WHERE employee_id=%s", [status, employee_id])
        s.log(f"Contract status for employee {employee_id}: {status}")
    return back(employee_id)


@bp.route("/employees/<int:employee_id>/contract.pdf")
@s.login_required("employer")
def contract_pdf(employee_id):
    record = owned_employee(employee_id)
    row = db.one("SELECT * FROM employment_contracts WHERE employee_id=%s", [employee_id])
    if not row:
        abort(404)
    org = db.one("SELECT organisation_name FROM employers WHERE user_id=%s", [g.user["id"]])
    return send_file(pdfs.contract(org["organisation_name"], record, row, json.loads(row["details"]),
                                   CONTRACT_FIELDS), mimetype="application/pdf",
                     as_attachment=True, download_name=f"contract-draft-{employee_id}.pdf")
