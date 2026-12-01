import re
import sqlite3
from datetime import datetime

from backend.services.account_service import get_default_account
from backend.utils.money import parse_amount
from backend.utils.responses import ApiError


def _clean_account_no(value) -> str:
    return re.sub(r"\D", "", str(value or "")).strip()


def _resolve_account(db, data):
    acct_no = _clean_account_no(data.get("account_number") or data.get("account_no"))
    if acct_no:
        try:
            row = db.execute(
                """
                SELECT id, account_number, holder_name, balance_paise
                FROM accounts
                WHERE account_number = ?
                """,
                (acct_no,),
            ).fetchone()
            if row:
                return row
        except sqlite3.Error:
            pass
    return get_default_account(db)


def deposit_cheque(db, data):
    """Record cheque deposit, increment balance_paise, and log transaction."""
    cheque_no = re.sub(r"\D", "", str(data.get("cheque_no") or "")).strip()
    if not re.fullmatch(r"\d{6}", cheque_no):
        raise ApiError("invalid_cheque_no", 422)

    try:
        parsed_amount = parse_amount(data.get("amount"))
        amount_rupees = float(parsed_amount)
    except (ValueError, TypeError):
        raise ApiError("invalid_amount", 422)

    if amount_rupees <= 0:
        raise ApiError("invalid_amount", 422)

    amount_paise = int(round(amount_rupees * 100))

    raw_date = str(data.get("date") or "").strip()
    now = datetime.now()
    if raw_date:
        try:
            d = datetime.strptime(raw_date[:10], "%Y-%m-%d").date()
            txn_ts = (
                now.strftime("%Y-%m-%d %H:%M:%S")
                if d == now.date()
                else f"{d.isoformat()} {now.strftime('%H:%M:%S')}"
            )
        except ValueError:
            raise ApiError("invalid_date", 422)
    else:
        txn_ts = now.strftime("%Y-%m-%d %H:%M:%S")

    account = _resolve_account(db, data)
    if not account:
        raise ApiError("account_not_found", 404)

    account_id = account["id"]
    current_paise = int(account["balance_paise"] or 0)
    new_paise = current_paise + amount_paise
    reference_no = f"CHQ-{now:%Y%m%d}-{cheque_no}"

    try:
        db.execute(
            """
            INSERT INTO cheque_deposits (account_id, cheque_no, amount, cheque_date, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (
                account_id,
                cheque_no,
                round(amount_paise / 100, 2),
                txn_ts[:10],
            ),
        )
        db.execute(
            "UPDATE accounts SET balance_paise = ? WHERE id = ?",
            (new_paise, account_id),
        )
        cur = db.execute(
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
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                reference_no,
                account_id,
                txn_ts,
                "CREDIT",
                "CHEQUE",
                f"Cheque deposit #{cheque_no}",
                amount_paise,
                new_paise,
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        raise ApiError("duplicate_cheque", 409)
    except sqlite3.Error:
        db.rollback()
        raise ApiError("deposit_failed", 500)

    return reference_no or f"CHQ{cur.lastrowid:06d}"