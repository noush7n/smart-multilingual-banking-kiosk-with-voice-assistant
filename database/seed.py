"""Creates database/kiosk.db from schema.sql and fills it from sample_data/.

Run by hand any time to reset the demo data:
    python database/seed.py
"""
import csv
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
CSV_PATH = BASE_DIR / "sample_data" / "transactions.csv"
DEFAULT_DB = BASE_DIR / "database" / "kiosk.db"

DEMO_ACCOUNT_NUMBER = "123456784821"   # shown masked as XXXX XXXX 4821
DEMO_HOLDER = "RAMESH KUMAR"
DEMO_BALANCE = 12450.75


def build_database(db_path=DEFAULT_DB):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        cur = conn.execute(
            "INSERT INTO accounts (account_number, holder_name, balance) VALUES (?, ?, ?)",
            (DEMO_ACCOUNT_NUMBER, DEMO_HOLDER, DEMO_BALANCE),
        )
        account_id = cur.lastrowid
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                conn.execute(
                    "INSERT INTO transactions (account_id, txn_date, description, type, amount) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (account_id, row["txn_date"], row["description"], row["type"], float(row["amount"])),
                )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    build_database(target)
    print("Database created:", target)
