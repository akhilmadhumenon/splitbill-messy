from decimal import Decimal, InvalidOperation

PAISE = 100


def parse_paise(value):
    """Turn an amount such as "100.00" into integer paise. Raise ValueError if bad."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise ValueError("amount")
    text = str(value).strip().replace("Rs", "").replace("₹", "").strip()
    try:
        number = Decimal(text)
    except InvalidOperation as error:
        raise ValueError("amount") from error
    if not number.is_finite() or number <= 0:
        raise ValueError("amount")
    paise = number * PAISE
    if paise != paise.to_integral_value():
        raise ValueError("amount")
    return int(paise)


def as_money(paise):
    return f"{paise // PAISE}.{paise % PAISE:02d}"
