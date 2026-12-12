from app.currency_utils import as_money, to_float


def _whole_rupee_shares(amount, participants):
    total = int(round(to_float(amount)))
    count = len(participants)
    base, leftover = divmod(total, count)
    shares = []
    for index, _person in enumerate(participants):
        shares.append(base + (1 if index < leftover else 0))
    return shares


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        participants = expense["participants"] or list(members)
        shares = _whole_rupee_shares(expense["amount"], participants)
        total = sum(shares)
        payer = expense["payer"]
        balances[payer] = balances[payer] + total
        for person, share in zip(participants, shares, strict=True):
            balances[person] = balances[person] - share
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = sorted(
        ((-amount, name) for name, amount in balances.items() if amount < 0)
    )
    creditors = sorted(
        ((amount, name) for name, amount in balances.items() if amount > 0)
    )
    transfers = []
    i = 0
    j = 0
    while i < len(debtors) and j < len(creditors):
        owed, debtor = debtors[i]
        due, creditor = creditors[j]
        paid = min(owed, due)
        transfers.append(
            {"from": debtor, "to": creditor, "amount": as_money(paid)}
        )
        owed = owed - paid
        due = due - paid
        debtors[i] = (owed, debtor)
        creditors[j] = (due, creditor)
        if owed <= 0:
            i += 1
        if due <= 0:
            j += 1
    return transfers
