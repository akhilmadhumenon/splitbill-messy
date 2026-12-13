import os

from fastapi.testclient import TestClient

from app.main import create_app


def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "contract.db"))
    return TestClient(create_app())


def test_100_rupees_leftovers_follow_listed_order(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )

    assert response.status_code == 201
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_expense_without_participants_uses_group_order(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Asha", "Dev", "Rhea"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "cab"},
    )

    assert response.status_code == 201
    assert response.json()["participants"] == ["Asha", "Dev", "Rhea"]


def test_paying_only_for_self_creates_no_transfer(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Solo", "participants": ["Asha"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "50.00",
            "description": "coffee",
            "participants": ["Asha"],
        },
    )

    assert response.status_code == 201
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == []


def test_apostrophe_name_is_preserved(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Team", "participants": ["O'Brien", "Asha"]},
    )

    assert created.status_code == 201
    assert created.json()["participants"] == ["O'Brien", "Asha"]


def test_missing_group_is_404(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)

    assert client.get("/groups/999").status_code == 404
    assert client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "10.00", "description": "x"},
    ).status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404


def test_bad_amount_is_not_500(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Team", "participants": ["Asha"]},
    )
    group_id = created.json()["id"]

    for amount in (None, "", "10", "10.0", "-10.00", "10.00Rs", "0.00", 10):
        response = client.post(
            f"/groups/{group_id}/expenses",
            json={"payer": "Asha", "amount": amount, "description": "x"},
        )
        assert response.status_code in (400, 422)


def test_unknown_payer_and_participant_are_rejected(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Team", "participants": ["Asha", "Dev"]},
    )
    group_id = created.json()["id"]

    payer_response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Rhea", "amount": "10.00", "description": "x"},
    )
    participant_response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "10.00",
            "description": "x",
            "participants": ["Rhea"],
        },
    )

    assert payer_response.status_code in (400, 422)
    assert participant_response.status_code in (400, 422)


def test_blank_group_and_participant_names_are_rejected(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)

    assert client.post(
        "/groups",
        json={"name": " ", "participants": ["Asha"]},
    ).status_code in (400, 422)
    assert client.post(
        "/groups",
        json={"name": "Team", "participants": [""]},
    ).status_code in (400, 422)


def test_currency_helpers_parse_format_and_reject_bad_values():
    from app.currency_utils import as_money, parse_rupee_cents, round_rupees

    assert parse_rupee_cents("001.05") == 105
    assert as_money("001.05") == "1.05"
    assert round_rupees("100.50") == 100.5

    for value in ("", "10", "10.0", "-10.00", "Rs10.00", 10, 10.0):
        try:
            parse_rupee_cents(value)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid amount accepted: {value!r}")


def test_payload_helpers_and_exception_swallow():
    from app.exceptions import swallow
    from app.models import expense_payload, group_payload, transfer_payload

    assert group_payload(1, "Team", ["Asha"]) == {
        "id": 1,
        "name": "Team",
        "participants": ["Asha"],
    }
    assert expense_payload(2, "Asha", "10.00", "cab", ["Asha"])["amount"] == "10.00"
    assert transfer_payload("Dev", "Asha", "34.00") == {
        "from": "Dev",
        "to": "Asha",
        "amount": "34.00",
    }

    @swallow
    def broken():
        raise RuntimeError("broken")

    assert broken().status_code == 500


def test_config_and_summary_helpers(monkeypatch):
    from app.config import currency_label, database_path
    from app.notifications import format_summary

    monkeypatch.setenv("SPLITBILL_DB", "custom.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    monkeypatch.setenv("CURRENCY", "₹")

    assert database_path() == "custom.db"
    assert currency_label() == "INR"
    assert format_summary("Dinner", []) == "Dinner is settled"
    assert format_summary("Dinner", [{"from": "Dev", "to": "Asha", "amount": "34.00"}]).endswith(
        "Dev pays Asha ₹ 34.00"
    )


def test_settlement_edge_cases_directly():
    from app.settlement_engine import balances_for, settle

    assert balances_for([], ["Asha", "Dev"]) == {"Asha": 0, "Dev": 0}
    assert settle([], ["Asha", "Dev"]) == []

    expenses = [{
        "payer": "Asha",
        "amount": "100.01",
        "participants": ["Dev", "Rhea", "Asha"],
    }]
    transfers = settle(expenses, ["Dev", "Rhea", "Asha"])
    assert len(transfers) == 2


def test_summary_route(tmp_path, monkeypatch):
    client = make_client(tmp_path, monkeypatch)
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]},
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

    response = client.get(f"/groups/{group_id}/summary")
    assert response.status_code == 200
    assert "Dev pays Asha" in response.json()["summary"]


def test_demo_runs(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "demo.db"))
    from app.demo import main

    main()
    output = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in output
