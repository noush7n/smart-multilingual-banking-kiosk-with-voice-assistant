"""SQLite connection helpers. All queries elsewhere use ? placeholders (parameterised)."""
import sqlite3
from pathlib import Path

from flask import current_app, g

from database.seed import build_database


def get_db():
    """One connection per request, closed automatically at the end."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)
    # First run: create the database file and fill it with demo data.
    if not Path(app.config["DATABASE"]).exists():
        build_database(app.config["DATABASE"])
