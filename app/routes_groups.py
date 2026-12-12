from fastapi import APIRouter, HTTPException

from app.db import get_group, insert_group
from app.models import group_payload

router = APIRouter()


def _is_name(value):
    return isinstance(value, str) and bool(value.strip())


def get_group_or_404(group_id):
    group = get_group(group_id)
    if group is None:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.post("/groups", status_code=201)
def post_group(payload: dict):
    name = payload.get("name")
    if not _is_name(name):
        raise HTTPException(status_code=400, detail="Group name cannot be blank")

    participants = payload.get("participants")
    if not isinstance(participants, list) or not participants or not all(map(_is_name, participants)):
        raise HTTPException(status_code=400, detail="Provide a non-empty list of participant names")
    if len(participants) != len(set(participants)):
        raise HTTPException(status_code=400, detail="Participant names must be unique")

    group_id = insert_group(name, participants)
    return group_payload(group_id, name, participants)


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    return get_group_or_404(group_id)
