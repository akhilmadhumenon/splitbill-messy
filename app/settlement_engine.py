from app.currency_utils import PAISE, as_money, parse_paise


def split_shares(total, count):
    """Split integer paise into `count` shares; leftovers go to the earlier names."""
    unit = PAISE if total % PAISE == 0 else 1
    units, extra = divmod(total // unit, count)
    return [(units + (1 if index < extra else 0)) * unit for index in range(count)]


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount = parse_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] += amount
        shares = split_shares(amount, len(participants))
        for person, share in zip(participants, shares, strict=True):
            balances[person] -= share
    return balances


def _owed_lists(balances):
    debtors = sorted((-v, k) for k, v in balances.items() if v < 0)
    creditors = sorted((v, k) for k, v in balances.items() if v > 0)
    return debtors, creditors


def settle(expenses, members):
    debtors, creditors = _owed_lists(balances_for(expenses, members))
    transfers = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        (owed, debtor), (due, creditor) = debtors[i], creditors[j]
        paid = min(owed, due)
        transfers.append({"from": debtor, "to": creditor, "amount": as_money(paid)})
        debtors[i], creditors[j] = (owed - paid, debtor), (due - paid, creditor)
        i += debtors[i][0] == 0
        j += creditors[j][0] == 0
    return transfers
