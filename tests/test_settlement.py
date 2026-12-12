import os

from fastapi.testclient import TestClient

from app.main import create_app
from app.models import transfer_payload


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def test_dinner_split_gives_leftover_to_earlier_names(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200
    transfers = {
        (item["from"], item["to"]): item["amount"]
        for item in response.json()["transfers"]
    }
    assert transfers[("Dev", "Asha")] == "34.00"
    assert transfers[("Rhea", "Asha")] == "33.00"


def test_omitted_participants_uses_group_order(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]
    posted = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    assert posted.status_code == 201
    assert posted.json()["participants"] == ["Dev", "Rhea", "Asha"]
    transfers = {
        (item["from"], item["to"]): item["amount"]
        for item in client.get(f"/groups/{group_id}/settlement").json()["transfers"]
    }
    assert transfers[("Dev", "Asha")] == "34.00"
    assert transfers[("Rhea", "Asha")] == "33.00"


def test_self_pay_creates_no_transfer(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Solo", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "40.00",
            "description": "snack",
            "participants": ["Asha"],
        },
    )
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == []


def test_missing_group_is_404(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.get("/groups/999/settlement").status_code == 404
    assert client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "x"},
    ).status_code == 404


def test_unknown_payer_is_400(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Rhea", "amount": "10.00", "description": "cab"},
    )
    assert response.status_code in (400, 422)


def test_blank_group_name_is_400(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.post(
        "/groups",
        json={"name": "  ", "participants": ["Asha"]},
    )
    assert response.status_code in (400, 422)


def test_blank_participant_is_400(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", ""]},
    )
    assert response.status_code in (400, 422)


def test_bad_amount_is_400(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]
    for amount in ("nope", "10.999", "10.9", "10", "0.00", "-5.00", 10.00):
        response = client.post(
            f"/groups/{group_id}/expenses",
            json={"payer": "Asha", "amount": amount, "description": "cab"},
        )
        assert response.status_code in (400, 422), amount


def test_obrien_name_is_stored(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    response = client.post(
        "/groups",
        json={"name": "Pub", "participants": ["O'Brien", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == ["O'Brien", "Asha"]
    group_id = response.json()["id"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "O'Brien",
            "amount": "20.00",
            "description": "pints",
            "participants": ["O'Brien", "Asha"],
        },
    )
    assert expense.status_code == 201
    assert expense.json()["payer"] == "O'Brien"


def test_read_group_and_summary(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]
    assert client.get(f"/groups/{group_id}").json()["name"] == "Friday dinner"
    assert client.get("/groups/404").status_code == 404
    client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "dinner"},
    )
    summary = client.get(f"/groups/{group_id}/summary")
    assert summary.status_code == 200
    text = summary.json()["summary"]
    assert "Friday dinner" in text
    assert "34.00" in text
    settled = client.post(
        "/groups",
        json={"name": "Quiet", "participants": ["Asha"]},
    ).json()["id"]
    quiet = client.get(f"/groups/{settled}/summary").json()["summary"]
    assert quiet == "Quiet is settled"


def test_unknown_expense_participant_rejected(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    group_id = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    ).json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": "cab",
            "participants": ["Asha", "Rhea"],
        },
    )
    assert response.status_code in (400, 422)


def test_duplicate_names_rejected(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Asha"]},
    ).status_code in (400, 422)
    group_id = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    ).json()["id"]
    assert client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": "cab",
            "participants": ["Asha", "Asha"],
        },
    ).status_code in (400, 422)


def test_empty_participants_list_rejected(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.post(
        "/groups",
        json={"name": "Trip", "participants": []},
    ).status_code in (400, 422)
    group_id = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    ).json()["id"]
    assert client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": "cab",
            "participants": [],
        },
    ).status_code in (400, 422)


def test_transfer_payload_shape():
    assert transfer_payload("Dev", "Asha", "34.00") == {
        "from": "Dev",
        "to": "Asha",
        "amount": "34.00",
    }


def test_blank_payer_rejected(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    group_id = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev"]},
    ).json()["id"]
    assert client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "  ", "amount": "10.00", "description": "cab"},
    ).status_code in (400, 422)


def test_demo_prints_dinner_settlement(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    from app.demo import main

    main()
    out = capsys.readouterr().out
    assert "34.00" in out
    assert "33.00" in out


def test_invalid_bodies_and_types():
    from app.exceptions import swallow
    from app.routes_expenses import _check_expense
    from app.routes_groups import _require_name

    try:
        _require_name("nope")
        assert False
    except ValueError:
        pass
    try:
        _check_expense("nope", ["Asha"])
        assert False
    except ValueError:
        pass
    try:
        _check_expense(
            {"payer": "Asha", "amount": "10.00", "description": 9},
            ["Asha"],
        )
        assert False
    except ValueError:
        pass

    @swallow
    def boom():
        raise RuntimeError("x")

    assert boom().status_code == 500


def test_missing_summary_is_404(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    assert client.get("/groups/999/summary").status_code == 404
