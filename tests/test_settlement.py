import os

import pytest
from fastapi.testclient import TestClient

from app import demo
from app.main import create_app
from app.settlement_engine import settle, split_shares
from app.validation import require_dict

CREATED = 201
NOT_FOUND = 404
INTERNAL = 500
BAD = (400, 422)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    return TestClient(create_app())


def make_group(client, people=("Dev", "Rhea", "Asha")):
    body = {"name": "G", "participants": list(people)}
    return client.post("/groups", json=body).json()["id"]


def add(client, gid, **body):
    body.setdefault("description", "x")
    return client.post(f"/groups/{gid}/expenses", json=body)


def test_leftover_rupee_goes_to_earlier_names():
    assert split_shares(10000, 3) == [3400, 3300, 3300]
    assert split_shares(10100, 3) == [3400, 3400, 3300]


def test_spec_example(client):
    gid = make_group(client)
    everyone = ["Dev", "Rhea", "Asha"]
    add(client, gid, payer="Asha", amount="100.00", participants=everyone)
    transfers = client.get(f"/groups/{gid}/settlement").json()["transfers"]
    assert {"from": "Dev", "to": "Asha", "amount": "34.00"} in transfers
    assert {"from": "Rhea", "to": "Asha", "amount": "33.00"} in transfers
    assert len(transfers) == 2  # noqa: PLR2004


def test_omitted_participants_means_whole_group(client):
    gid = make_group(client)
    add(client, gid, payer="Asha", amount="100.00")
    transfers = client.get(f"/groups/{gid}/settlement").json()["transfers"]
    owed = {t["from"]: t["amount"] for t in transfers}
    assert owed == {"Dev": "34.00", "Rhea": "33.00"}


def test_empty_participants_means_whole_group(client):
    gid = make_group(client)
    add(client, gid, payer="Asha", amount="100.00", participants=[])
    transfers = client.get(f"/groups/{gid}/settlement").json()["transfers"]
    assert len(transfers) == 2  # noqa: PLR2004


def test_paying_only_for_yourself_makes_no_transfer(client):
    gid = make_group(client)
    add(client, gid, payer="Asha", amount="40.00", participants=["Asha"])
    assert client.get(f"/groups/{gid}/settlement").json() == {"transfers": []}


def test_payer_not_in_participants_is_owed_full_amount():
    expenses = [{"payer": "Asha", "amount": "90.00", "participants": ["Dev", "Rhea"]}]
    transfers = settle(expenses, ["Dev", "Rhea", "Asha"])
    assert [t["amount"] for t in transfers] == ["45.00", "45.00"]


def test_missing_group_is_404(client):
    assert client.get("/groups/999").status_code == NOT_FOUND
    assert client.get("/groups/999/settlement").status_code == NOT_FOUND
    assert add(client, 999, payer="A", amount="1.00").status_code == NOT_FOUND


BAD_AMOUNTS = ["abc", "-5", "0", "nan", "inf", "1.234", "", None, True]


@pytest.mark.parametrize("amount", BAD_AMOUNTS)
def test_bad_amount_is_refused(client, amount):
    gid = make_group(client)
    assert add(client, gid, payer="Asha", amount=amount).status_code in BAD


def test_unknown_payer_and_participant_are_refused(client):
    gid = make_group(client)
    assert add(client, gid, payer="Zed", amount="10.00").status_code in BAD
    response = add(client, gid, payer="Asha", amount="10.00", participants=["Zed"])
    assert response.status_code in BAD


def test_blank_names_are_refused(client):
    response = client.post("/groups", json={"name": "  ", "participants": ["A"]})
    assert response.status_code in BAD
    response = client.post("/groups", json={"name": "G", "participants": ["A", " "]})
    assert response.status_code in BAD


def test_apostrophe_name_is_stored(client):
    gid = make_group(client, ("O'Brien", "Asha"))
    assert client.get(f"/groups/{gid}").json()["participants"] == ["O'Brien", "Asha"]
    assert add(client, gid, payer="O'Brien", amount="10.00").status_code == CREATED


def test_summary(client):
    gid = make_group(client)
    assert client.get(f"/groups/{gid}/summary").json()["summary"] == "G is settled"
    add(client, gid, payer="Asha", amount="100.00")
    summary = client.get(f"/groups/{gid}/summary").json()["summary"]
    assert "Dev pays Asha Rs 34.00" in summary
    assert client.get("/groups/999/summary").status_code == NOT_FOUND


def test_paise_amounts_split_in_paise():
    assert split_shares(10001, 3) == [3334, 3334, 3333]


def test_amount_with_currency_prefix_is_accepted(client):
    gid = make_group(client)
    assert add(client, gid, payer="Asha", amount="Rs 10.5").status_code == CREATED
    assert add(client, gid, payer="Asha", amount="₹20").status_code == CREATED


def test_duplicate_and_non_list_participants_are_refused(client):
    gid = make_group(client)
    for bad in (["Dev", "Dev"], "Dev", ["Dev", 5], [" "]):
        response = add(client, gid, payer="Asha", amount="9.00", participants=bad)
        assert response.status_code in BAD
    empty = {"name": "G", "participants": []}
    assert client.post("/groups", json=empty).status_code in BAD
    dup = {"name": "G", "participants": ["A", "A"]}
    assert client.post("/groups", json=dup).status_code in BAD


def test_non_string_description_and_payer_are_refused(client):
    gid = make_group(client)
    response = add(client, gid, payer="Asha", amount="9.00", description=5)
    assert response.status_code in BAD
    assert add(client, gid, payer=None, amount="9.00").status_code in BAD
    assert client.post("/groups", json=["x"]).status_code in BAD


def test_validators_reject_non_dict_body():
    with pytest.raises(ValueError):
        require_dict([])


def test_unexpected_error_is_500(client, monkeypatch):
    def boom(_):
        raise RuntimeError("db down")

    monkeypatch.setattr("app.routes_groups.require_group", boom)
    assert client.get("/groups/1").status_code == INTERNAL


def test_demo_runs(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "demo.db"))
    demo.main()
    out = capsys.readouterr().out
    assert "Dev pays Asha ₹34.00" in out
    assert "Rhea pays Asha ₹33.00" in out
