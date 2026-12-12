from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db import insert_group, require_group
from app.exceptions import swallow
from app.models import group_payload
from app.validation import clean_people, clean_text, require_dict

router = APIRouter()


def _require_name(payload):
    payload = require_dict(payload)
    name = clean_text(payload.get("name"), "name")
    people = clean_people(payload.get("participants"))
    if not people:
        raise ValueError("participants")
    return name, people


@router.post("/groups")
@swallow
def post_group(payload: dict):
    name, participants = _require_name(payload)
    group_id = insert_group(name, participants)
    content = group_payload(group_id, name, participants)
    return JSONResponse(status_code=201, content=content)


@router.get("/groups/{group_id}")
@swallow
def read_group(group_id: int):
    return JSONResponse(content=require_group(group_id))
