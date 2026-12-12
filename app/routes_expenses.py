from fastapi import APIRouter, HTTPException

from app.currency_utils import format_paise, parse_paise
from app.db import insert_expense, list_expenses
from app.models import expense_payload
from app.notifications import format_summary
from app.routes_groups import get_group_or_404
from app.settlement_engine import settle

router = APIRouter()


def _check_amount(amount):
    try:
        paise = parse_paise(amount)
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Use a rupee string such as 100.00") from error
    if paise == 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    return format_paise(paise)


def _check_participants(participants, members):
    if participants is None:
        return members
    if not isinstance(participants, list) or not participants:
        raise HTTPException(status_code=400, detail="Provide a non-empty list of participants")
    if any(not isinstance(person, str) or person not in members for person in participants):
        raise HTTPException(status_code=400, detail="All participants must belong to the group")
    if len(participants) != len(set(participants)):
        raise HTTPException(status_code=400, detail="Participant names must be unique")
    return participants


@router.post("/groups/{group_id}/expenses", status_code=201)
def post_expense(group_id: int, payload: dict):
    group = get_group_or_404(group_id)
    members = group["participants"]
    payer = payload.get("payer")
    if not isinstance(payer, str) or payer not in members:
        raise HTTPException(status_code=400, detail="Payer must belong to the group")

    amount = _check_amount(payload.get("amount"))
    description = payload.get("description")
    if description is not None and not isinstance(description, str):
        raise HTTPException(status_code=400, detail="Description must be a string")
    description = (description or "").strip()
    participants = _check_participants(payload.get("participants"), members)

    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return expense_payload(expense_id, payer, amount, description, participants)


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = get_group_or_404(group_id)
    return {"transfers": settle(list_expenses(group_id), group["participants"])}


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = get_group_or_404(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return {"summary": format_summary(group["name"], transfers)}
