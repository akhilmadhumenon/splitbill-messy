import os

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def make_group(client, participants=("Dev", "Rhea", "Asha")):
    return client.post("/groups", json={"name": "Friday", "participants": list(participants)}).json()["id"]


def pay(client, group_id, payer, amount, participants=None):
    body = {"payer": payer, "amount": amount, "description": "dinner"}
    if participants is not None:
        body["participants"] = participants
    return client.post(f"/groups/{group_id}/expenses", json=body)


def transfers(client, group_id):
    return client.get(f"/groups/{group_id}/settlement").json()["transfers"]


def test_leftover_rupee_goes_to_earliest_name(client):
    group_id = make_group(client)
    assert pay(client, group_id, "Asha", "100.00", ["Dev", "Rhea", "Asha"]).status_code == 201
    assert transfers(client, group_id) == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_payer_only_expense_creates_no_transfer(client):
    group_id = make_group(client)
    pay(client, group_id, "Asha", "50.00", ["Asha"])
    assert transfers(client, group_id) == []


def test_missing_participants_splits_across_whole_group(client):
    group_id = make_group(client, ["Asha", "Dev"])
    response = pay(client, group_id, "Asha", "50.00")
    assert response.json()["participants"] == ["Asha", "Dev"]
    assert transfers(client, group_id) == [{"from": "Dev", "to": "Asha", "amount": "25.00"}]


def test_apostrophe_name_is_stored_and_settled(client):
    group_id = make_group(client, ["O'Brien", "Dev"])
    assert pay(client, group_id, "O'Brien", "10.00").status_code == 201
    assert transfers(client, group_id) == [{"from": "Dev", "to": "O'Brien", "amount": "5.00"}]


def test_payer_not_in_group_is_refused(client):
    group_id = make_group(client)
    assert pay(client, group_id, "Mallory", "10.00").status_code == 400


def test_unknown_participant_is_refused(client):
    group_id = make_group(client)
    assert pay(client, group_id, "Asha", "10.00", ["Asha", "Mallory"]).status_code == 400


@pytest.mark.parametrize("amount", ["abc", "1.005", True, "-5.00", "0", "NaN", None])
def test_bad_amount_is_refused_not_crashed(client, amount):
    group_id = make_group(client)
    assert pay(client, group_id, "Asha", amount).status_code == 400


def test_blank_group_name_is_refused(client):
    response = client.post("/groups", json={"name": "  ", "participants": ["Asha"]})
    assert response.status_code == 400


def test_blank_participant_is_refused(client):
    response = client.post("/groups", json={"name": "Trip", "participants": ["Asha", " "]})
    assert response.status_code == 400


def test_missing_group_is_404(client):
    assert client.get("/groups/999").status_code == 404
    assert client.get("/groups/99999999999999999999999").status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404
    assert client.get("/groups/999/summary").status_code == 404
    assert pay(client, 999, "Asha", "10.00").status_code == 404


def test_names_with_quotes_cannot_break_sql(client):
    group_id = make_group(client, ["Dev'); DROP TABLE groups; --", "Asha"])
    assert client.get(f"/groups/{group_id}").json()["participants"][0] == "Dev'); DROP TABLE groups; --"
