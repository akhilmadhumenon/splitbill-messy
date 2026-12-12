import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "test.db"))
    with TestClient(create_app()) as test_client:
        yield test_client


def create_group(client, names=("Dev", "Rhea", "Asha"), name="Dinner"):
    response = client.post("/groups", json={"name": name, "participants": list(names)})
    assert response.status_code == 201
    return f"/groups/{response.json()['id']}"


@pytest.mark.parametrize(
    ("amount", "participants", "expected"),
    [
        ("100.00", {}, {"Dev": "34.00", "Rhea": "33.00"}),
        ("100.00", {"participants": ["Rhea", "Dev", "Asha"]}, {"Rhea": "34.00", "Dev": "33.00"}),
        ("101.00", {}, {"Dev": "34.00", "Rhea": "34.00"}),
        ("100.50", {}, {"Dev": "34.00", "Rhea": "33.50"}),
        ("100.00", {"participants": ["Asha"]}, {}),
    ],
)
def test_settlement_uses_every_paisa(client, amount, participants, expected):
    group = create_group(client)
    expense = {"payer": "Asha", "amount": amount, **participants}
    assert client.post(f"{group}/expenses", json=expense).status_code == 201

    response = client.get(f"{group}/settlement")
    assert response.status_code == 200
    transfers = response.json()["transfers"]
    assert all(transfer["to"] == "Asha" for transfer in transfers)
    assert {transfer["from"]: transfer["amount"] for transfer in transfers} == expected
    assert len(transfers) == len(expected)


def test_settlement_nets_expenses_with_different_payers(client):
    group = create_group(client)
    for payer, amount in [("Asha", "100.00"), ("Dev", "50.00")]:
        assert client.post(f"{group}/expenses", json={"payer": payer, "amount": amount}).status_code == 201

    assert client.get(f"{group}/settlement").json() == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "1.00"},
            {"from": "Rhea", "to": "Asha", "amount": "50.00"},
        ]
    }


def test_names_and_descriptions_round_trip(client, monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    group = create_group(client, ("  O'Brien  ", "Asha"), "O'Brien's dinner")
    response = client.get(group)
    assert response.status_code == 200
    assert response.json()["name"] == "O'Brien's dinner"
    assert response.json()["participants"] == ["  O'Brien  ", "Asha"]

    expense = {"payer": "  O'Brien  ", "amount": "50.00", "description": "Asha's dinner"}
    response = client.post(f"{group}/expenses", json=expense)
    assert response.status_code == 201
    assert response.json()["description"] == expense["description"]
    assert client.get(f"{group}/settlement").json() == {
        "transfers": [{"from": "Asha", "to": "  O'Brien  ", "amount": "25.00"}]
    }
    assert "INR 25.00" in client.get(f"{group}/summary").json()["summary"]


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": None},
        {"amount": 100},
        {"amount": "NaN"},
        {"amount": "Infinity"},
        {"amount": "0.00"},
        {"amount": "-1.00"},
        {"amount": "10.001"},
        {"payer": "Unknown"},
        {"participants": ["Unknown"]},
        {"participants": ["Dev", "Dev"]},
        {"participants": []},
    ],
)
def test_invalid_expense_is_rejected_without_storing_it(client, changes):
    group = create_group(client)
    expense = {"payer": "Asha", "amount": "100.00", **changes}
    assert client.post(f"{group}/expenses", json=expense).status_code in (400, 422)
    assert client.get(f"{group}/settlement").json() == {"transfers": []}


@pytest.mark.parametrize(
    "payload",
    [{"name": " ", "participants": ["Asha"]}, {"name": "Dinner", "participants": ["Asha", " "]}],
)
def test_blank_names_are_rejected(client, payload):
    assert client.post("/groups", json=payload).status_code in (400, 422)


def test_missing_group_returns_not_found(client):
    group = "/groups/999"
    assert client.get(group).status_code == 404
    assert client.get(f"{group}/settlement").status_code == 404
    assert client.get(f"{group}/summary").status_code == 404
    assert client.post(f"{group}/expenses", json={"payer": "Asha", "amount": "10.00"}).status_code == 404
