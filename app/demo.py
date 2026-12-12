import os
import tempfile

from fastapi.testclient import TestClient

from app.main import create_app


def main() -> None:
    handle, path = tempfile.mkstemp(prefix="splitbill-", suffix=".db")
    os.close(handle)
    os.environ["SPLITBILL_DB"] = path
    client = TestClient(create_app())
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
    settlement = client.get(f"/groups/{group_id}/settlement").json()
    print("Asha paid ₹100.00 for dinner. Dev is listed first, so Dev owes ₹34.00.")
    for transfer in settlement["transfers"]:
        print(f"{transfer['from']} pays {transfer['to']} ₹{transfer['amount']}")


if __name__ == "__main__":
    main()
