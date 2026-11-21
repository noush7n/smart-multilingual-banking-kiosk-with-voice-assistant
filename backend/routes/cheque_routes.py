from flask import Blueprint, request

from backend.db import get_db
from backend.services.cheque_service import deposit_cheque
from backend.utils.responses import ApiError, ok

bp = Blueprint("cheque", __name__)

# POST /api/cheque/scan is added in Phase 5 (OCR).


@bp.post("/cheque/deposit")
def cheque_deposit():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("invalid_json", 400)
    reference = deposit_cheque(get_db(), data)
    return ok({"status": "ok", "reference": reference})
@bp.post("/cheque/scan")
def cheque_scan():
    return ok({"status": "ok"})