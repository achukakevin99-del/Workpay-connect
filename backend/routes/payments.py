"""Payment Readiness Hub: clients, invoices, payment requests and manual payment records."""
import secrets
from datetime import date
from decimal import Decimal

from flask import Blueprint, abort, flash, g, redirect, render_template, request, send_file, url_for

import db
import pdfs
import security as s

bp = Blueprint("payments", __name__, url_prefix="/payments")
METHODS = ["M-Pesa (recorded manually)", "Bank transfer", "Cash", "Cheque", "Other"]
USERS = ("employer", "jobseeker")


def money(v):
    return Decimal(str(v or 0)).quantize(Decimal("0.01"))


def invoices_for(user_id):
    rows = db.query(
        "SELECT i.*, c.name AS client_name, COALESCE((SELECT SUM(amount) FROM payments p "
        "WHERE p.invoice_id=i.id),0) AS paid FROM invoices i JOIN clients c ON c.id=i.client_id "
        "WHERE i.user_id=%s ORDER BY i.id DESC", [user_id])
    for r in rows:
        r["total"], r["paid"] = money(r["total"]), money(r["paid"])
        r["balance"] = r["total"] - r["paid"]
        if r["status"] in ("Sent", "Pending") and r["due_date"] < date.today().isoformat():
            r["status"] = "Overdue"
    return rows


def summary():
    live = [r for r in invoices_for(g.user["id"]) if r["status"] != "Draft"]
    return {"invoiced": sum((r["total"] for r in live), Decimal(0)),
            "paid": sum((r["paid"] for r in live), Decimal(0)),
            "outstanding": sum((r["balance"] for r in live), Decimal(0)),
            "overdue": sum(1 for r in live if r["status"] == "Overdue")}


def owned_invoice(invoice_id):
    row = next((r for r in invoices_for(g.user["id"]) if r["id"] == invoice_id), None)
    if not row:
        abort(404)
    return row


def parts(invoice):
    return (db.one("SELECT * FROM clients WHERE id=%s", [invoice["client_id"]]),
            db.query("SELECT * FROM invoice_items WHERE invoice_id=%s ORDER BY id", [invoice["id"]]),
            db.query("SELECT * FROM payments WHERE invoice_id=%s ORDER BY paid_on, id", [invoice["id"]]))


@bp.route("/")
def index():
    if not g.user or g.user["role"] not in USERS:
        return render_template("payments.html", invoices=None)
    history = db.query("SELECT p.*, i.invoice_number FROM payments p JOIN invoices i ON i.id=p.invoice_id "
                       "WHERE i.user_id=%s ORDER BY p.paid_on DESC, p.id DESC", [g.user["id"]])
    return render_template("payments.html", invoices=invoices_for(g.user["id"]), stats=summary(),
                           history=history)


@bp.route("/clients", methods=["GET", "POST"])
@s.login_required(*USERS)
def clients():
    if request.method == "POST":
        try:
            values = [g.user["id"], s.text("name", "Client name"), s.email(),
                      s.text("phone", "Phone", 30, False)]
        except s.Invalid as e:
            flash(str(e), "danger")
        else:
            db.execute("INSERT INTO clients (user_id,name,email,phone) VALUES (%s,%s,%s,%s)", values)
            flash("Client saved.", "success")
            return redirect(url_for("payments.clients"))
    rows = db.query("SELECT * FROM clients WHERE user_id=%s ORDER BY name", [g.user["id"]])
    return render_template("clients.html", clients=rows)


@bp.route("/new", methods=["GET", "POST"])
@s.login_required(*USERS)
def new_invoice():
    mine = db.query("SELECT * FROM clients WHERE user_id=%s ORDER BY name", [g.user["id"]])
    if not mine:
        flash("Add a client first.", "info")
        return redirect(url_for("payments.clients"))
    if request.method == "POST":
        try:
            client_id = s.choice("client_id", "client", [str(c["id"]) for c in mine])
            kind = s.choice("doc_type", "document type", ["Invoice", "Payment request"])
            business = s.text("business_name", "Business name")
            issued, due = s.iso_date("invoice_date", "Date"), s.iso_date("due_date", "Payment deadline")
            if due < issued:
                raise s.Invalid("The payment deadline cannot be before the invoice date.")
            items = []
            for desc, qty, price in zip(*(request.form.getlist(n) for n in
                                          ("description", "quantity", "unit_price"))):
                if not (desc.strip() or price.strip()):
                    continue
                if not desc.strip() or len(desc) > 255:
                    raise s.Invalid("Each item needs a description of up to 255 characters.")
                q = s.number(qty, "Quantity", "0.01", "100000")
                p = s.number(price, "Unit price")
                items.append((desc.strip(), q, p, (q * p).quantize(Decimal("0.01"))))
            if not items or len(items) > 50:
                raise s.Invalid("Add between 1 and 50 items.")
            total = sum(i[3] for i in items)  # always calculated on the server
            if total > Decimal("999999999999"):
                raise s.Invalid("The total is too large.")
        except s.Invalid as e:
            flash(str(e), "danger")
        else:
            prefix = "INV" if kind == "Invoice" else "REQ"
            new_id = db.execute(
                "INSERT INTO invoices (user_id,client_id,doc_type,invoice_number,business_name,invoice_date,"
                "due_date,total) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                [g.user["id"], client_id, kind, f"TMP-{secrets.token_hex(12)}",
                 business, issued, due, str(total)])
            # The database id makes the number unique, even with simultaneous requests
            db.execute("UPDATE invoices SET invoice_number=%s WHERE id=%s",
                       [f"{prefix}-{date.today().year}-{new_id:05d}", new_id])
            for d, q, p, line in items:
                db.execute("INSERT INTO invoice_items (invoice_id,description,quantity,unit_price,line_total) "
                           "VALUES (%s,%s,%s,%s,%s)", [new_id, d, str(q), str(p), str(line)])
            s.log(f"Created {kind.lower()} {new_id}")
            return redirect(url_for("payments.view", invoice_id=new_id))
    return render_template("invoice_form.html", clients=mine, today=date.today().isoformat())


@bp.route("/<int:invoice_id>")
@s.login_required(*USERS)
def view(invoice_id):
    invoice = owned_invoice(invoice_id)
    client, items, paid = parts(invoice)
    return render_template("invoice.html", i=invoice, client=client, items=items, payments=paid,
                           methods=METHODS, today=date.today().isoformat())


@bp.post("/<int:invoice_id>/status")
@s.login_required(*USERS)
def set_status(invoice_id):
    invoice = owned_invoice(invoice_id)
    status = request.form.get("status")
    # Paid comes only from recorded payments; Overdue only from the due date
    if status in ("Sent", "Pending") and invoice["balance"] > 0:
        db.execute("UPDATE invoices SET status=%s WHERE id=%s", [status, invoice_id])
        s.log(f"Invoice {invoice_id} marked {status}")
    return redirect(url_for("payments.view", invoice_id=invoice_id))


@bp.post("/<int:invoice_id>/payment")
@s.login_required(*USERS)
def pay(invoice_id):
    invoice = owned_invoice(invoice_id)
    try:
        if invoice["status"] == "Draft":
            raise s.Invalid("Mark the invoice as Sent before recording a payment.")
        if invoice["balance"] <= 0:
            raise s.Invalid("This invoice is already fully paid.")
        amount = s.number(request.form.get("amount", ""), "Amount", "0.01")
        if amount > invoice["balance"]:
            raise s.Invalid("The payment is larger than the balance.")
        method = s.choice("method", "payment method", METHODS)
        reference = s.text("reference", "Reference", 80, False)
        paid_on = s.iso_date("paid_on", "Payment date")
        if paid_on > date.today().isoformat():
            raise s.Invalid("The payment date cannot be in the future.")
    except s.Invalid as e:
        flash(str(e), "danger")
    else:
        db.execute("INSERT INTO payments (invoice_id,amount,method,reference,paid_on) VALUES (%s,%s,%s,%s,%s)",
                   [invoice_id, str(amount), method, reference, paid_on])
        db.execute("UPDATE invoices SET status=%s WHERE id=%s",
                   ["Paid" if amount == invoice["balance"] else "Pending", invoice_id])
        s.log(f"Recorded payment on invoice {invoice_id}")
        flash("Payment recorded. This does not move or confirm any money.", "success")
    return redirect(url_for("payments.view", invoice_id=invoice_id))


@bp.post("/<int:invoice_id>/delete")
@s.login_required(*USERS)
def delete(invoice_id):
    if owned_invoice(invoice_id)["status"] != "Draft":
        flash("Only drafts can be deleted.", "danger")
        return redirect(url_for("payments.view", invoice_id=invoice_id))
    db.execute("DELETE FROM invoices WHERE id=%s", [invoice_id])
    flash("Draft deleted.", "info")
    return redirect(url_for("payments.index"))


@bp.route("/<int:invoice_id>/pdf")
@s.login_required(*USERS)
def pdf(invoice_id):
    invoice = owned_invoice(invoice_id)
    client, items, _ = parts(invoice)
    return send_file(pdfs.invoice(invoice, client, items), mimetype="application/pdf",
                     as_attachment=True, download_name=f"{invoice['invoice_number']}.pdf")
