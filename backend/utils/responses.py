"""Standard JSON replies. We return codes and data, never Hindi/English sentences."""
from flask import jsonify


class ApiError(Exception):
    """Raise this anywhere; the app turns it into {"error": code} with a status."""

    def __init__(self, code, status=422):
        super().__init__(code)
        self.code = code
        self.status = status


def ok(data=None, status=200):
    return jsonify(data if data is not None else {"status": "ok"}), status


def error(code, status):
    return jsonify({"error": code}), status
