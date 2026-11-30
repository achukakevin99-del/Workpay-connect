"""Run from the project folder:  python -m pytest -v   (uses a temporary SQLite database)."""
import io
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import db  # noqa: E402
from app import create_app  # noqa: E402
from knowledge_base import TOPICS, match  # noqa: E402
from routes.auth import FAILED  # noqa: E402


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DB_ENGINE": "sqlite", "SQLITE_PATH": str(tmp_path / "t.db"),
                      "UPLOAD_DIR": str(tmp_path / "up")})
    for name in ("schema.sql", "sample_data.sql"):
        db.run_script(app.config, (ROOT / "database" / name).read_text(encoding="utf-8"))
    FAILED.clear()
    return app


def token(c):
    c.get("/about")
    with c.session_transaction() as s:
        return s["csrf"]


def post(c, url, data=None, **kw):
    return c.post(url, data={**(data or {}), "csrf": token(c)}, **kw)


def login(app, email="employer@example.com", password="Demo@12345"):
    c = app.test_client()
    post(c, "/login", {"email": email, "password": password})
    return c


def sql(app, statement, params=()):
    with app.app_context():
        return db.query(statement, params)


def register(c, **changes):
    data = {"role": "employer", "full_name": "New Boss", "email": "new@example.com",
            "organisation": "Org", "password": "Secret123", "confirm": "Secret123"}
    return post(c, "/register", {**data, **changes}, follow_redirects=True).get_data(as_text=True)


EMPLOYEE = {"full_name": "Jane Test", "job_title": "Cook", "nationality": "Ugandan", "is_foreign": "1",
            "employment_type": "Fixed term", "start_date": "2027-01-01", "salary": "25000",
            "duration_months": "12", "required_documents": "Food handling certificate"}
CONTRACT = {f: "Sample <b>text</b> & terms" for f in
            ["employer_address", "age", "sex", "permanent_address", "job_description", "place_of_work",
             "hours", "pay_interval", "leave", "sick_pay", "notice"]}


# 1. Registration and login
def test_registration_and_login(app):
    c = app.test_client()
    assert "Account created" in register(c)
    assert "already registered" in register(c, email="NEW@example.com")
    assert "do not match" in register(c, email="b@example.com", confirm="x")
    assert "Password needs" in register(c, email="b@example.com", password="abcdefgh", confirm="abcdefgh")
    assert "valid account type" in register(c, email="b@example.com", role="admin")
    stored = sql(app, "SELECT password_hash FROM users WHERE email='new@example.com'")[0]["password_hash"]
    assert "Secret123" not in stored
    c = login(app, "new@example.com", "Secret123")
    assert c.get("/dashboard/employer").status_code == 200
    post(c, "/logout")
    assert c.get("/dashboard/employer").status_code == 302


def test_login_lockout(app):
    c = app.test_client()
    for _ in range(5):
        post(c, "/login", {"email": "worker@example.com", "password": "wrong"})
    assert post(c, "/login", {"email": "worker@example.com", "password": "Demo@12345"}).status_code == 429


# 2. Dashboards and roles
@pytest.mark.parametrize("email,allowed", [("employer@example.com", "/dashboard/employer"),
                                           ("worker@example.com", "/dashboard/job-seeker"),
                                           ("admin@example.com", "/admin/")])
def test_dashboards_are_role_based(app, email, allowed):
    c = login(app, email)
    for url in ("/dashboard/employer", "/dashboard/job-seeker", "/admin/"):
        assert c.get(url).status_code == (200 if url == allowed else 403)


def test_all_get_links_work(app):
    for email in ("employer@example.com", "worker@example.com", "admin@example.com", None):
        c = login(app, email) if email else app.test_client()
        seen, queue = set(), ["/"]
        while queue:
            url = queue.pop()
            if url in seen:
                continue
            seen.add(url)
            r = c.get(url, follow_redirects=True)
            assert r.status_code == 200, (email, url, r.status_code)
            if r.mimetype == "text/html":
                queue += re.findall(r'href="(/[^"#]*)"', r.get_data(as_text=True))


# 3 and 4. Compliance checklist and contract
def test_checklist_contract_and_reminders(app):
    c = login(app)
    url = post(c, "/compliance/employees/new", EMPLOYEE).headers["Location"]
    page = c.get(url).get_data(as_text=True)
    assert "Form 25" in page and "Food handling certificate" in page and "not determined" in page
    eid = int(url.rsplit("/", 1)[1])
    assert {r["status"] for r in sql(app, "SELECT status FROM compliance_checklists WHERE employee_id=%s", [eid])} == {"Missing"}
    local = post(c, "/compliance/employees/new", {**EMPLOYEE, "is_foreign": "0"}).headers["Location"]
    assert "Form 25" not in c.get(local).get_data(as_text=True)
    soon = (date.today() + timedelta(days=10)).isoformat()
    post(c, f"{url}/permit", {"permit_class": "D", "reference_number": "X", "expiry_date": soon})
    assert "recorded permit expiry" in c.get("/dashboard/employer").get_data(as_text=True)
    post(c, f"{url}/contract", {**CONTRACT, "end_date": "2027-12-31"})
    pdf = c.get(f"{url}/contract.pdf")
    assert pdf.data.startswith(b"%PDF")
    from pypdf import PdfReader
    words = "".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf.data)).pages)
    assert "DRAFT" in words and "<b>text</b>" in words
    post(c, f"{url}/contract/status", {"status": "Signed"})
    assert sql(app, "SELECT status FROM employment_contracts WHERE employee_id=%s", [eid])[0]["status"] == "Signed"


def test_employee_validation(app):
    c = login(app)
    for bad in ({"salary": "-1"}, {"salary": "NaN"}, {"start_date": "soon"}, {"duration_months": "0"}):
        assert post(c, "/compliance/employees/new", {**EMPLOYEE, **bad}).status_code == 200
    assert len(sql(app, "SELECT id FROM employees")) == 1


# 5, 6, 7. Invoices, PDF and payments
def make_invoice(c, **changes):
    client_id = 1
    data = {"client_id": str(client_id), "doc_type": "Invoice", "business_name": "Studio",
            "invoice_date": "2026-01-01", "due_date": "2026-01-10",
            "description": ["Design", "Hosting"], "quantity": ["3", "2.5"], "unit_price": ["0.10", "100"]}
    return post(c, "/payments/new", {**data, **changes})


def test_invoice_calculation_pdf_and_payments(app):
    c = login(app, "worker@example.com")
    url = make_invoice(c).headers["Location"]
    iid = int(url.rsplit("/", 1)[1])
    row = lambda: sql(app, "SELECT * FROM invoices WHERE id=%s", [iid])[0]
    assert round(float(row()["total"]), 2) == 250.30 and row()["status"] == "Draft"
    pay = lambda amount: post(c, f"{url}/payment", {"amount": amount, "method": "Cash",
                                                     "paid_on": date.today().isoformat()})
    pay("10")
    assert not sql(app, "SELECT id FROM payments WHERE invoice_id=%s", [iid])  # drafts take no payment
    post(c, f"{url}/status", {"status": "Sent"})
    assert "Overdue" in c.get(url).get_data(as_text=True)
    pay("999")
    pay("100")
    assert row()["status"] == "Pending"
    pay("150.30")
    assert row()["status"] == "Paid"
    assert len(sql(app, "SELECT id FROM payments WHERE invoice_id=%s", [iid])) == 2
    from pypdf import PdfReader
    words = "".join(p.extract_text() for p in PdfReader(io.BytesIO(c.get(f"{url}/pdf").data)).pages)
    assert row()["invoice_number"] in words and "250.30" in words and "NOT a KRA eTIMS" in words


def test_dashboard_totals_and_validation(app):
    c = login(app, "worker@example.com")
    page = c.get("/payments/").get_data(as_text=True)
    for value in ("KES 15,000.00", "KES 5,000.00", "KES 10,000.00"):
        assert value in page
    for bad in ({"quantity": ["0", "1"]}, {"due_date": "2025-01-01"}, {"client_id": "999"}):
        assert make_invoice(c, **bad).status_code == 200
    assert len(sql(app, "SELECT id FROM invoices")) == 1


# 8 and 9. Assistant and languages
def ask(c, message, lang="en"):
    return post(c, "/assistant/ask", {"message": message, "language": lang}).get_json()


def test_every_suggested_question_matches_its_topic():
    for topic in TOPICS:
        for lang in ("en", "sw"):
            assert match(topic[lang][0]) is topic


@pytest.mark.parametrize("question,topic", [
    ("Can my employer fire me without notice?", "dispute"), ("Nimefukuzwa kazi", "dispute"),
    ("Do I need a work permit?", "permit"), ("How many days of annual leave do I get?", "rights"),
    ("My client has not paid", "unpaid")])
def test_free_text_matching(question, topic):
    assert match(question)["id"] == topic


def test_assistant_replies(app):
    c = login(app, "worker@example.com")
    assert "written contract" in ask(c, "What should be included in an employment contract?")["text"]
    assert "mkataba" in ask(c, "Mkataba wa ajira unapaswa kuwa na nini?", "sw")["text"]
    assert "do not have verified" in ask(c, "What is the weather today?")["text"]
    assert "Sina taarifa" in ask(c, "Bei ya mahindi", "sw")["text"]
    assert len(sql(app, "SELECT id FROM chatbot_messages")) == 8
    post(c, "/assistant/clear")
    assert not sql(app, "SELECT id FROM chatbot_messages")


def test_withdrawn_source_withdraws_answer(app):
    admin = login(app, "admin@example.com")
    post(admin, "/admin/sources/1", {"title": "T", "url": "https://example.com", "last_checked": "2026-11-26"})
    assert "do not have verified" in ask(app.test_client(), "contract")["text"]


# 10. Database relationships and constraints
def test_database_constraints(app):
    import sqlite3
    with app.app_context():
        for statement in ("INSERT INTO employees (employer_id,full_name,job_title,nationality,employment_type,start_date,salary) VALUES (99,'a','b','c','d','2026-01-01',1)",
                          "INSERT INTO users (full_name,email,password_hash,role) VALUES ('x','worker@example.com','h','employer')",
                          "UPDATE invoices SET status='Wrong'"):
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(statement)
        db.execute("DELETE FROM users WHERE id=3")
        assert not db.query("SELECT id FROM invoices")
        assert not db.query("SELECT id FROM payments")


def test_report_queries_run(app):
    text = (ROOT / "database" / "reports.sql").read_text(encoding="utf-8")
    statements = [x for x in text.split(";\n") if "SELECT" in x]
    assert len(statements) == 6
    for statement in statements:
        sql(app, statement)


# 12. Security
def test_csrf_and_headers(app):
    c = app.test_client()
    assert c.post("/login", data={}).status_code == 400
    assert c.post("/contact", data={"csrf": "bad"}).status_code == 400
    headers = c.get("/").headers
    assert headers["X-Frame-Options"] == "DENY" and "default-src 'self'" in headers["Content-Security-Policy"]


def test_users_cannot_reach_other_records(app):
    owner = login(app)
    post(owner, "/compliance/employees/1/documents",
         {"document": (io.BytesIO(b"%PDF-1.4 test"), "id.pdf")})
    assert owner.get("/compliance/documents/1").status_code == 200
    other = app.test_client()
    register(other)
    other = login(app, "new@example.com", "Secret123")
    for url in ("/compliance/employees/1", "/compliance/documents/1", "/payments/1", "/payments/1/pdf"):
        assert other.get(url).status_code == 404, url
    for url in ("/compliance/employees/1/delete", "/payments/1/payment", "/payments/1/status", "/notifications/1/read"):
        assert post(other, url).status_code == 404, url
    assert make_invoice(other).status_code == 302  # no clients of their own, so sent to add one
    assert len(sql(app, "SELECT id FROM invoices")) == 1


def test_upload_rejects_disguised_files(app):
    c = login(app)
    for name, body in (("x.exe", b"MZ"), ("x.pdf", b"<script>"), ("x.html", b"%PDF")):
        post(c, "/compliance/employees/1/documents", {"document": (io.BytesIO(body), name)})
    assert not sql(app, "SELECT id FROM documents")


def test_injection_and_escaping(app):
    c = app.test_client()
    post(c, "/login", {"email": "' OR 1=1 --", "password": "x"})
    assert c.get("/admin/").status_code == 302
    post(c, "/contact", {"name": "<script>alert(1)</script>", "email": "a@b.co", "message": "hi"})
    page = login(app, "admin@example.com").get("/admin/").get_data(as_text=True)
    assert "<script>alert(1)" not in page and "&lt;script&gt;" in page


def test_deactivated_user_loses_access(app):
    worker, admin = login(app, "worker@example.com"), login(app, "admin@example.com")
    post(admin, "/admin/users/3/toggle")
    assert worker.get("/dashboard/job-seeker").status_code == 302
