from app.config import currency_label


def format_summary(group_name, transfers):
    if not transfers:
        return group_name + " is settled"
    currency = currency_label()
    bits = [group_name]
    for transfer in transfers:
        who = f"{transfer['from']} pays {transfer['to']}"
        bits.append(f"{who} {currency} {transfer['amount']}")
    return " | ".join(bits)
