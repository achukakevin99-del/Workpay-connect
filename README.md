# WorkPay Connect - Smart Legal & Financial Access Platform
Competition prototype. Flask, Bootstrap 5, MySQL (with a SQLite quick start).

## Easiest start on Windows
Extract the zip (right-click > **Extract All**), then double-click `start_windows.bat`. It assumes the default SQLite setup.
**Do not open the files in `frontend/templates` directly**; they only work through the running app.

## Quick start in VS Code
Needs Python 3.10+ and internet (Bootstrap and Font Awesome load from a CDN).

1. Unzip. **File > Open Folder** > `workpay-connect`. Open **Terminal > New Terminal**.
2. `python -m venv venv`
3. Activate: PowerShell `venv\Scripts\Activate.ps1` | Command Prompt `venv\Scripts\activate.bat` | macOS/Linux `source venv/bin/activate`
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and set `SECRET_KEY` to a long random string.
6. `python backend/init_db.py --sample` (run once)
7. `python backend/app.py` and open http://127.0.0.1:5000

If PowerShell blocks activation: `Set-ExecutionPolicy -Scope Process RemoteSigned`.

### Demo accounts (password `Demo@12345`)
`employer@example.com`, `worker@example.com`, `admin@example.com`.
Sample data is for local testing only. For real use, skip `--sample` and run `python backend/create_admin.py`.

## Using MySQL (8.0.16 or newer)
**MySQL Workbench:** connect, **File > Open SQL Script** > `database/schema.sql`, click the lightning icon. Repeat with `sample_data.sql` (once, optional).

**VS Code:** install a MySQL client extension, connect to your server, open each file and run all statements.

Then edit `.env`: `DB_ENGINE=mysql` plus your `MYSQL_USER` and `MYSQL_PASSWORD`, and restart. Skip `init_db.py`.
A dedicated MySQL user with rights on `workpay_connect` only is safer than `root`.

**The MySQL path has not been run against a MySQL server.** Test it before your presentation.

## Tests
`python -m pytest -v` (uses temporary SQLite files; your data is not touched).

## Folders
`backend/` app and routes | `frontend/` templates, CSS, JS | `database/` SQL | `images/` pictures | `docs/` documentation | `tests/`

To reset the SQLite database, stop the app, delete `database/workpay.db` and repeat step 6.
# Workpay-connect
