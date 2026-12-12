import re

_AMOUNT = re.compile(r"^\d+\.\d{2}$")


def to_float(value):
    if isinstance(value, str):
        value = value.strip().replace("Rs", "").replace("₹", "")
    return float(value)


def parse_amount(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    cleaned = value.strip().replace("Rs", "").replace("₹", "").strip()
    if not _AMOUNT.fullmatch(cleaned):
        raise ValueError("amount")
    amount = float(cleaned)
    if amount <= 0:
        raise ValueError("amount")
    return cleaned


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    return f"{round_rupees(value):.2f}"
