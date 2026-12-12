from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.currency_utils import as_money, parse_paise
from app.db import insert_expense, list_expenses, require_group
from app.exceptions import swallow
from app.models import expense_payload
from app.notifications import format_summary
from app.settlement_engine import settle
from app.validation import clean_people, clean_text, require_dict

router = APIRouter()


def _check_expense(payload, members):
    payload = require_dict(payload)
    payer = clean_text(payload.get("payer"), "payer")
    if payer not in members:
        raise ValueError("payer")
    amount = parse_paise(payload.get("amount"))
    description = payload.get("description") or ""
    if not isinstance(description, str):
        raise ValueError("description")
    chosen = payload.get("participants")
    whole_group = chosen is None or chosen == []
    participants = list(members) if whole_group else clean_people(chosen)
    if any(person not in members for person in participants):
        raise ValueError("participant")
    return payer, as_money(amount), description.strip(), participants


@router.post("/groups/{group_id}/expenses")
@swallow
def post_expense(group_id: int, payload: dict):
    group = require_group(group_id)
    members = group["participants"]
    payer, amount, description, participants = _check_expense(payload, members)
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    content = expense_payload(expense_id, payer, amount, description, participants)
    return JSONResponse(status_code=201, content=content)


@router.get("/groups/{group_id}/settlement")
@swallow
def read_settlement(group_id: int):
    group = require_group(group_id)
    expenses = list_expenses(group_id)
    transfers = settle(expenses, group["participants"])
    return JSONResponse(content={"transfers": transfers})


@router.get("/groups/{group_id}/summary")
@swallow
def read_summary(group_id: int):
    group = require_group(group_id)
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
