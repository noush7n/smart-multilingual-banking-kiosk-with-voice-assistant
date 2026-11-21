"""Helpers for rupee amounts."""
from decimal import Decimal, InvalidOperation

MAX_AMOUNT = Decimal("10000000")  # 1 crore, a sanity limit


def parse_amount(value):
    """Turn 25000, '25,000.50' or '₹ 25000' into a float with 2 decimals.
    Raises ValueError if it is not a sensible positive amount."""
    if isinstance(value, bool) or value is None:
        raise ValueError("bad amount")
    try:
        if isinstance(value, (int, float)):
            number = Decimal(str(value))
        elif isinstance(value, str):
            text = value.replace("₹", "").replace("Rs.", "").replace("Rs", "")
            number = Decimal(text.replace(",", "").strip())
        else:
            raise ValueError("bad amount")
    except InvalidOperation:
        raise ValueError("bad amount")
    if not number.is_finite() or number <= 0 or number > MAX_AMOUNT:
        raise ValueError("bad amount")
    return float(number.quantize(Decimal("0.01")))


def tidy(value):
    """18000.0 -> 18000 (whole numbers look cleaner in JSON), 12450.75 stays."""
    value = round(float(value), 2)
    return int(value) if value.is_integer() else value
