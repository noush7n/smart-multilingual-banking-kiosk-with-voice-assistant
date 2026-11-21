import re
from datetime import date, datetime

from backend.services.account_service import get_default_account
from backend.utils.responses import ApiError

PAN_PATTERN = re.compile(r"[A-Z]{5}[0-9]{4}[A-Z]")
AADHAAR_FULL = re.compile(r"\d{12}")
AADHAAR_MASKED = re.compile(r"X{8}\d{4}")


def _clean_id(doc_type, raw):
    """Returns the value that is safe to store. Aadhaar is cut down to its last 4 digits."""
    text = re.sub(r"[\s-]", "", str(raw or "")).upper()
    if doc_type == "pan":
        if not PAN_PATTERN.fullmatch(text):
            raise ApiError("invalid_id_number", 422)
        return text
    # aadhaar: accept 12 digits, or an already masked number like XXXX XXXX 1234
    if AADHAAR_FULL.fullmatch(text) or AADHAAR_MASKED.fullmatch(text):
        return "XXXX XXXX " + text[-4:]
    raise ApiError("invalid_id_number", 422)


def verify_kyc(db, data):
    doc_type = str(data.get("doc_type", "")).strip().lower()
    if doc_type not in ("aadhaar", "pan"):
        raise ApiError("invalid_doc_type", 422)

    name = " ".join(str(data.get("name", "")).split())
    if not name or len(name) > 100:
        raise ApiError("invalid_name", 422)

    try:
        dob = datetime.strptime(str(data.get("dob", "")).strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ApiError("invalid_dob", 422)
    if dob > date.today() or dob.year < 1900:
        raise ApiError("invalid_dob", 422)

    id_masked = _clean_id(doc_type, data.get("id_number"))

    account = get_default_account(db)
    cur = db.execute(
        "INSERT INTO kyc_records (account_id, doc_type, name, id_masked, dob) VALUES (?, ?, ?, ?, ?)",
        (account["id"], doc_type, name, id_masked, dob.isoformat()),
    )
    db.commit()
    return "KYC%06d" % cur.lastrowid
