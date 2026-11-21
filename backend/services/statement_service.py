from backend.services.account_service import get_default_account, mask_account
from backend.utils.money import tidy


def get_mini_statement(db):
    """Latest 5 transactions, newest first. Account number is always masked."""
    account = get_default_account(db)
    rows = db.execute(
        "SELECT txn_date, description, type, amount FROM transactions "
        "WHERE account_id = ? ORDER BY txn_date DESC, id DESC LIMIT 5",
        (account["id"],),
    ).fetchall()
    return {
        "account": mask_account(account["account_number"]),
        "balance": tidy(account["balance"]),
        "transactions": [
            {"date": r["txn_date"], "desc": r["description"], "type": r["type"], "amount": tidy(r["amount"])}
            for r in rows
        ],
    }
