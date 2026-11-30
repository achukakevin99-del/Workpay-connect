"""Create the tables. Add --sample to load demo records."""
import sys

import db
from config import ROOT, Config

settings = {k: getattr(Config, k) for k in dir(Config) if k.isupper()}
if settings["DB_ENGINE"] == "mysql":
    print("For MySQL, import database/schema.sql in MySQL Workbench (see README).")
    sys.exit(0)
db.run_script(settings, (ROOT / "database" / "schema.sql").read_text(encoding="utf-8"))
if "--sample" in sys.argv:
    db.run_script(settings, (ROOT / "database" / "sample_data.sql").read_text(encoding="utf-8"))
print("Database ready:", settings["SQLITE_PATH"])
