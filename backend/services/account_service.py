"""Which account does the kiosk serve? One configured demo account (no login)."""
from flask import current_app

from backend.utils.responses import ApiError


def mask_account(account_number):
    """301245670022 -> 'XXXX XXXX 0022' (the full number never leaves the server)."""
    return "XXXX XXXX " + str(account_number)[-4:]


def get_default_account(db):
    default_acct = current_app.config.get("DEFAULT_ACCOUNT_NUMBER", "301245670022")
    row = db.execute(
        "SELECT id, account_number, holder_name, balance_paise FROM accounts WHERE account_number = ?",
        (default_acct,),
    ).fetchone()
    if row is None:
        raise ApiError("account_not_found", 404)
    return row