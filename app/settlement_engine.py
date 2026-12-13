from app.currency_utils import format_rupee_cents, parse_rupee_cents


def _shares(amount_cents, participants):
    count = len(participants)
    if count == 0:
        return []

    if amount_cents % 100 == 0:
        whole_rupees = amount_cents // 100
        base, extra = divmod(whole_rupees, count)
        return [base * 100 + (100 if index < extra else 0)
                for index in range(count)]

    base, extra = divmod(amount_cents, count)
    return [base + (1 if index < extra else 0)
            for index in range(count)]


def balances_for(expenses, members):
    balances = {member: 0 for member in members}
    for expense in expenses:
        amount_cents = parse_rupee_cents(expense["amount"])
        participants = expense["participants"] or list(members)
        balances[expense["payer"]] = balances[expense["payer"]] + amount_cents
        shares = _shares(amount_cents, participants)
        for person, share in zip(participants, shares):
            balances[person] = balances[person] - share
    return balances


def settle(expenses, members):
    balances = balances_for(expenses, members)
    debtors = [(name, -balances[name]) for name in members if balances[name] < 0]
    creditors = [(name, balances[name]) for name in members if balances[name] > 0]

    transfers = []
    debtor_index = 0
    creditor_index = 0
    while debtor_index < len(debtors) and creditor_index < len(creditors):
        debtor, owed = debtors[debtor_index]
        creditor, due = creditors[creditor_index]
        paid = min(owed, due)
        if paid > 0:
            transfers.append({
                "from": debtor,
                "to": creditor,
                "amount": format_rupee_cents(paid),
            })

        owed -= paid
        due -= paid
        debtors[debtor_index] = (debtor, owed)
        creditors[creditor_index] = (creditor, due)
        if owed == 0:
            debtor_index += 1
        if due == 0:
            creditor_index += 1
    return transfers
