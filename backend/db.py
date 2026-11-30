"""Small database layer. SQL uses %s placeholders; values are always passed separately."""
import datetime as dt
import sqlite3

from flask import current_app, g


def connect(config):
    if config["DB_ENGINE"] == "mysql":
        import mysql.connector
        return mysql.connector.connect(
            host=config["MYSQL_HOST"], user=config["MYSQL_USER"],
            password=config["MYSQL_PASSWORD"], database=config["MYSQL_DATABASE"])
    conn = sqlite3.connect(config["SQLITE_PATH"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _cursor(sql, params):
    if "db" not in g:
        g.db = connect(current_app.config)
    if current_app.config["DB_ENGINE"] == "mysql":
        cur = g.db.cursor(dictionary=True, buffered=True)
    else:
        cur = g.db.cursor()
        sql = sql.replace("%s", "?")
    cur.execute(sql, tuple(params))
    return cur


def _clean(row):
    """Dates become ISO strings so both engines behave the same."""
    return {k: (v.isoformat() if isinstance(v, (dt.date, dt.datetime)) else v)
            for k, v in dict(row).items()}


def query(sql, params=()):
    return [_clean(r) for r in _cursor(sql, params).fetchall()]


def one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    return _cursor(sql, params).lastrowid


def finish(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.rollback() if error else conn.commit()
        conn.close()


def commit():
    if "db" in g:
        g.db.commit()


def run_script(config, text):
    """Run a .sql file on either engine."""
    conn = connect(config)
    if config["DB_ENGINE"] == "mysql":
        cur = conn.cursor()
        for statement in text.split(";\n"):
            lines = [x for x in statement.splitlines() if not x.startswith("--")]
            if "".join(lines).strip():
                cur.execute("\n".join(lines))
    else:
        text = "\n".join(x for x in text.splitlines()
                         if not x.startswith(("CREATE DATABASE", "USE ")))
        conn.executescript(text.replace("INT AUTO_INCREMENT PRIMARY KEY",
                                        "INTEGER PRIMARY KEY AUTOINCREMENT"))
    conn.commit()
    conn.close()
