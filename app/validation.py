def clean_text(value, field):
    """Return a stripped non-blank string or raise ValueError(field)."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(field)
    return value.strip()


def clean_people(values, field="participants"):
    """Return stripped, non-blank, unique names in their given order."""
    if not isinstance(values, list):
        raise ValueError(field)
    cleaned = []
    for value in values:
        name = clean_text(value, field)
        if name in cleaned:
            raise ValueError("duplicate")
        cleaned.append(name)
    return cleaned


def require_dict(payload):
    if not isinstance(payload, dict):
        raise ValueError("body")
    return payload
