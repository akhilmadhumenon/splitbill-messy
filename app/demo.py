import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import create_app


def load(client: TestClient) -> int:
    created = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    created.raise_for_status()
    group_id = created.json()["id"]
    expense = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )
    expense.raise_for_status()
    return group_id


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="splitbill-") as directory:
        database = {"SPLITBILL_DB": str(Path(directory) / "demo.db")}
        with patch.dict(os.environ, database), TestClient(create_app()) as client:
            group_id = load(client)
            settlement = client.get(f"/groups/{group_id}/settlement").raise_for_status().json()
    print("Asha paid ₹100.00 for dinner. Dev is listed first, so Dev should owe ₹34.00.")
    for transfer in settlement["transfers"]:
        print(f"{transfer['from']} pays {transfer['to']} ₹{transfer['amount']}")


if __name__ == "__main__":
    main()
