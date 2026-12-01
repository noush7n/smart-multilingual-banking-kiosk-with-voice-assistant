"""Create and fill the database:  python database/init_db.py
WARNING: running this deletes all existing data and starts fresh."""
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "kiosk.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"

# Demo bank branch details
BRANCHES = {
    "Ujjain": {
        "ifsc": "SMBK0000101",
        "branch_name": "Ujjain Branch"
    },
    "Dewas": {
        "ifsc": "SMBK0000102",
        "branch_name": "Dewas Branch"
    }
}

# ---------------------------------------------------------------------------
# The 4 account holders. Edit details here, then run this file again.
# rent_paise = monthly rent paid by that customer; salary_paise = monthly salary.
# ---------------------------------------------------------------------------
ACCOUNTS = [
    dict(
        number="301245670011",
        name="Arisha Ali",
        type="Savings",
        pin="1234",
        salary_paise=5500000,
        rent_paise=1200000,
        seed=1,
        opened="2021-06-15",
        mobile="9812300011",
        nominee="Mrs. Seema Ali",
        kyc="DONE",
        kyc_on="2025-03-14",
        branch="Ujjain"
    ),

    dict(
        number="301245670022",
        name="Noushin Shaikh",
        type="Savings",
        pin="4321",
        salary_paise=4200000,
        rent_paise=900000,
        seed=2,
        opened="2020-02-10",
        mobile="9812300022",
        nominee="Mr. Yunus Shaikh",
        kyc="DONE",
        kyc_on="2025-08-02",
        branch="Dewas"
    ),

    dict(
        number="301245670033",
        name="Prince Yadav",
        type="Savings",
        pin="2580",
        salary_paise=3800000,
        rent_paise=800000,
        seed=3,
        opened="2023-09-01",
        mobile="9812300033",
        nominee="Mr. Prahalad singh yadav",
        kyc="NOT_DONE",
        kyc_on=None,
        branch="Dewas"
    ),

    dict(
        number="301245670044",
        name="Mohammed Jaki",
        type="Current",
        pin="1357",
        salary_paise=7800000,
        rent_paise=1500000,
        seed=4,
        opened="2019-11-25",
        mobile="9812300044",
        nominee="Moiuddin Nagori",
        kyc="DONE",
        kyc_on="2026-11-20",
        branch="Ujjain"
    ),
]

# People who "write" cheques (used by the cheque module to check a cheque is genuine)
ISSUERS = [
    ("501100200301", "Sunrise Traders"),
    ("501100200302", "Kavita Joshi"),
    ("501100200303", "Metro Electricals"),
    ("501100200304", "Arjun Nair"),
]

OPENING_BALANCE = 2500000  # Rs 25,000.00 in paise

PEOPLE = ["Ramesh Kumar", "Sunita Patel", "Vikas Jain", "Pooja Mehta",
          "Anil Sharma", "Neha Gupta", "Rohit Verma", "Divya Iyer"]

# (channel, description with {p} for a person's name, (min_paise, max_paise))
DEBITS = [
    ("UPI", "UPI/Sent to {p}", (50000, 400000)),
    ("UPI", "UPI/Paid to Big Bazaar", (80000, 350000)),
    ("UPI", "UPI/Paid to Indian Oil Fuel Station", (100000, 300000)),
    ("UPI", "UPI/Paid to Zomato", (25000, 120000)),
    ("ATM", "ATM/Cash withdrawal - Vijay Nagar, Indore", (200000, 1000000)),
    ("BILL", "BILL/Electricity bill - MPPKVVCL", (80000, 350000)),
    ("BILL", "BILL/Mobile recharge - Jio", (24900, 99900)),
    ("POS", "POS/Card purchase - Treasure Island Mall", (150000, 600000)),
    ("IMPS", "IMPS/Sent to {p}", (100000, 500000)),
]
CREDITS = [
    ("UPI", "UPI/Received from {p}", (50000, 300000)),
    ("IMPS", "IMPS/Received from {p}", (100000, 400000)),
    ("INTEREST", "Interest credit - Savings account", (10000, 60000)),
    ("NEFT", "NEFT/Refund - Amazon", (20000, 150000)),
]


def build_events(rng, salary, rent, now):
    """Returns a time-ordered list of (when, kind, channel, description, amount_paise)."""
    events = []

    # Salary and rent every month (about 85, 55 and 25 days ago = 3 months of history)
    for days_ago in (85, 55, 25):
        when = (now - timedelta(days=days_ago)).replace(hour=10, minute=15, second=0)
        events.append((when, "CREDIT", "NEFT", "NEFT/Salary credit - Monthly salary", salary))
    for days_ago in (82, 52, 22):
        when = (now - timedelta(days=days_ago)).replace(hour=18, minute=40, second=0)
        events.append((when, "DEBIT", "NEFT", "NEFT/Sent to Landlord - House rent", rent))

    # Everyday transactions spread across the last 80 days
    for _ in range(24):
        when = now - timedelta(days=rng.randint(1, 80), hours=rng.randint(0, 10),
                               minutes=rng.randint(0, 59))
        if rng.random() < 0.78:
            kind, (channel, text, (low, high)) = "DEBIT", rng.choice(DEBITS)
        else:
            kind, (channel, text, (low, high)) = "CREDIT", rng.choice(CREDITS)
        description = text.format(p=rng.choice(PEOPLE))
        amount = rng.randint(low // 100, high // 100) * 100  # whole rupees
        events.append((when, kind, channel, description, amount))

    events.sort(key=lambda e: e[0])
    return events


def main():
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    now = datetime.now()
    counter = 0

    for acc in ACCOUNTS:
        branch_details = BRANCHES[acc["branch"]]

        cur = db.execute(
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
                pin_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                acc["number"],
                acc["name"],
                acc["type"],
                branch_details["ifsc"],
                branch_details["branch_name"],
                acc["opened"],
                acc["mobile"],
                acc["nominee"],
                acc["kyc"],
                acc["kyc_on"],
                generate_password_hash(acc["pin"]),
            ),
        )

        account_id = cur.lastrowid
        balance = OPENING_BALANCE
        txn_ids = []

        events = build_events(random.Random(acc["seed"]), acc["salary_paise"],
                              acc["rent_paise"], now)
        for when, kind, channel, desc, amount in events:
            if kind == "DEBIT" and amount > balance:
                continue  # never let the balance go negative
            balance += amount if kind == "CREDIT" else -amount
            counter += 1
            reference = f"TXN-{when:%Y%m%d}-{counter:06d}"
            cur = db.execute(
                "INSERT INTO transactions (reference_no, account_id, txn_date, txn_type, "
                "channel, description, amount_paise, balance_after_paise) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (reference, account_id, when.strftime("%Y-%m-%d %H:%M:%S"),
                 kind, channel, desc, amount, balance),
            )
            txn_ids.append(cur.lastrowid)

        # Leave the last 5 transactions "not yet printed" in the passbook
        last_printed = txn_ids[-6] if len(txn_ids) > 6 else 0
        db.execute(
            "UPDATE accounts SET balance_paise = ?, passbook_last_txn_id = ? WHERE id = ?",
            (balance, last_printed, account_id),
        )

    db.executemany(
        "INSERT INTO demo_issuers (issuer_account_no, issuer_name) VALUES (?, ?)", ISSUERS)
    db.execute(
        "INSERT INTO admin (username, password_hash) VALUES (?, ?)",
        ("admin", generate_password_hash("admin123")),
    )
    db.commit()
    db.close()

    print("Database created:", DB_PATH)
    print("Accounts: 4 | PINs: 1234 (Arisha), 4321 (Noushin), 2580 (Prince), 1357 (Jaki)")
    print("Admin login: admin / admin123")


if __name__ == "__main__":
    main()