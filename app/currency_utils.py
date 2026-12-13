import re


_RUPEE_AMOUNT = re.compile(r"^(\d+)\.(\d{2})$")


def parse_rupee_cents(value):
    if not isinstance(value, str):
        raise ValueError("amount")
    match = _RUPEE_AMOUNT.fullmatch(value)
    if match is None:
        raise ValueError("amount")
    rupees = int(match.group(1))
    paise = int(match.group(2))
    cents = rupees * 100 + paise
    if cents <= 0:
        raise ValueError("amount")
    return cents


def format_rupee_cents(cents):
    if not isinstance(cents, int) or cents < 0:
        raise ValueError("amount")
    rupees, paise = divmod(cents, 100)
    return f"{rupees}.{paise:02d}"


def to_float(value):
    """Compatibility helper; new logic should use parse_rupee_cents."""
    return parse_rupee_cents(value) / 100


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    if isinstance(value, str):
        cents = parse_rupee_cents(value)
        return format_rupee_cents(cents)
    if isinstance(value, int):
        cents = value
    elif isinstance(value, float):
        if value < 0:
            raise ValueError("amount")
        cents = round(value * 100)
    else:
        raise ValueError("amount")
    return format_rupee_cents(cents)
