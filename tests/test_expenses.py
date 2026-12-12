import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


def test_missing_participants_uses_all_group_members(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev", "Rhea"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "90.00", "description": "cab"},
    )

    assert response.status_code == 201
    assert response.json()["participants"] == ["Asha", "Dev", "Rhea"]


def test_invalid_amount_returns_422(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "not-money", "description": "cab"},
    )

    assert response.status_code == 422


def test_unknown_payer_returns_422(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Rhea", "amount": "50.00", "description": "cab"},
    )

    assert response.status_code == 422


def test_paying_only_for_self_creates_no_transfer(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "50.00",
            "description": "cab",
            "participants": ["Asha"],
        },
    )

    response = client.get(f"/groups/{group_id}/settlement")

    assert response.status_code == 200
    assert response.json()["transfers"] == []
