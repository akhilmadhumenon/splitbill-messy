"""Load the Friday dinner sample and print the settlement the app produces."""

import os

from fastapi.testclient import TestClient

from app.demo import load
from app.main import create_app


if __name__ == "__main__":
    os.environ.setdefault("SPLITBILL_DB", "splitbill.db")
    with TestClient(create_app()) as client:
        group_id = load(client)
        print(client.get(f"/groups/{group_id}/summary").json()["summary"])
