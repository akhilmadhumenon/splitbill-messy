"""Small request helpers shared by the test files."""


def make_group(client, people, name="Trip"):
    response = client.post("/groups", json={"name": name, "participants": people})
    assert response.status_code == 201
    return response.json()["id"]


def add_expense(client, group_id, payer, amount, participants=None):
    body = {"payer": payer, "amount": amount, "description": "x"}
    if participants is not None:
        body["participants"] = participants
    return client.post(f"/groups/{group_id}/expenses", json=body)


def settlement(client, group_id):
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200
    return response.json()["transfers"]


def transfer(frm, to, amount):
    return {"from": frm, "to": to, "amount": amount}
