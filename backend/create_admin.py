"""Create an administrator with your own password: python backend/create_admin.py"""
from getpass import getpass

from werkzeug.security import generate_password_hash

import db
from app import app

name = input("Full name: ").strip()
email = input("Email: ").strip().lower()
password = getpass("Password (10+ characters): ")
if not name or "@" not in email or len(password) < 10:
    raise SystemExit("Name, a valid email and a 10+ character password are required.")
with app.app_context():
    if db.one("SELECT id FROM users WHERE email=%s", [email]):
        raise SystemExit("That email is already registered.")
    db.execute("INSERT INTO users (full_name,email,password_hash,role) VALUES (%s,%s,%s,'admin')",
               [name, email, generate_password_hash(password)])
    db.commit()
print("Administrator created.")
