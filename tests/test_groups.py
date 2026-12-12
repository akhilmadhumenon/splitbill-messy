import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_missing_group_returns_404(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.get("/groups/999")

    assert response.status_code == 404


def test_blank_group_name_returns_422(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.post("/groups", json={"name": " ", "participants": ["Asha"]})

    assert response.status_code == 422


def test_blank_participant_returns_422(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.post("/groups", json={"name": "Dinner", "participants": [" "]})

    assert response.status_code == 422


def test_apostrophe_in_participant_name_is_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["O'Brien", "Asha"]},
    )

    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien", "Asha"]

    group_id = response.json()["id"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "O'Brien",
            "amount": "25.00",
            "description": "coffee",
            "participants": ["O'Brien"],
        },
    )

    assert expense.status_code == 201
    assert expense.json()["payer"] == "O'Brien"
