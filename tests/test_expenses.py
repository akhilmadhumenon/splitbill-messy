import os

from fastapi.testclient import TestClient

from app.main import create_app

CREATED = 201


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    group = {"name": "Trip", "participants": ["Asha", "Dev"]}
    created = client.post("/groups", json=group)
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == CREATED
    assert response.json()["payer"] == "Asha"
