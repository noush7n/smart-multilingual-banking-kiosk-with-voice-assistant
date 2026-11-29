"""Creates database/kiosk.db from schema.sql and fills it from sample_data/.

Run by hand any time to reset the demo data:
    python database/seed.py
"""
import csv
import hashlib
import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
CSV_PATH = BASE_DIR / "sample_data" / "transactions.csv"
DEFAULT_DB = BASE_DIR / "database" / "kiosk.db"

DEMO_ACCOUNT_NUMBER = "123456784821"  # shown masked as XXXX XXXX 4821
DEMO_HOLDER = "RAMESH KUMAR"
DEMO_BALANCE = 12450.75


def _hash_pin(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def build_database(db_path=DEFAULT_DB):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        starting_paise = round(DEMO_BALANCE * 100)
        cur = conn.execute(
            """
            INSERT INTO accounts (
                account_number,
                holder_name,
                type,
                ifsc_code,
                branch_name,
                opened_on,
                mobile_number,
                nominee_name,
                kyc_status,
                kyc_updated_on,
                pin_hash,
                balance_paise,
                passbook_last_txn_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                DEMO_ACCOUNT_NUMBER,
                DEMO_HOLDER,
                "SAVINGS",
                "KIOS0001234",
                "Main Branch",
                "2022-04-01",
                "9876543210",
                "SUNITA DEVI",
                "DONE",
                "2026-01-15",
                _hash_pin("1234"),
                starting_paise,
                0,
            ),
        )
        account_id = cur.lastrowid

        running_paise = starting_paise
        with open(CSV_PATH, newline="", encoding="utf-8") as f:
            for idx, row in enumerate(csv.DictReader(f), start=1):
                amount_paise = round(float(row["amount"]) * 100)
                raw_type = row["type"].strip().upper()
                if raw_type in ("CR", "CREDIT"):
                    txn_type = "CREDIT"
                    running_paise += amount_paise
                elif raw_type in ("DR", "DEBIT"):
                    txn_type = "DEBIT"
                    running_paise -= amount_paise
                else:
                    raise ValueError(f"Unsupported transaction type: {row['type']}")

                ref_no = row.get("reference_no") or f"TXN{idx:06d}"
                channel = row.get("channel") or "KIOSK"

                conn.execute(
                    """
                    INSERT INTO transactions (
                        reference_no,
                        account_id,
                        txn_date,
                        txn_type,
                        channel,
                        description,
                        amount_paise,
                        balance_after_paise
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ref_no,
                        account_id,
                        row["txn_date"],
                        txn_type,
                        channel,
                        row["description"],
                        amount_paise,
                        running_paise,
                    ),
                )

        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DB
    build_database(target)
    print("Database created:", target)