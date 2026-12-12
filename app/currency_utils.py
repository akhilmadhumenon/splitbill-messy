import re

_RUPEES = re.compile(r"[0-9]+\.[0-9]{2}")


def parse_paise(amount):
    if not isinstance(amount, str) or _RUPEES.fullmatch(amount) is None:
        raise ValueError("Amount must be a rupee string with two decimal places")
    rupees, paise = amount.split(".")
    return int(rupees) * 100 + int(paise)


def format_paise(amount):
    rupees, paise = divmod(amount, 100)
    return f"{rupees}.{paise:02d}"
