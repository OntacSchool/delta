from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..storage.db import get_session
from ..storage.repos import get_sample, list_samples


router = APIRouter(prefix="/samples", tags=["samples"])


@router.get("")
def list_all(session: Session = Depends(get_session)) -> list[dict]:
    rows = list_samples(session)
    return [
        {"id": r.id, "name": r.name, "payload": json.loads(r.payload_json)}
        for r in rows
    ]


@router.get("/{sample_id}")
def get_one(sample_id: str, session: Session = Depends(get_session)) -> dict:
    row = get_sample(session, sample_id)
    if not row:
        raise HTTPException(status_code=404, detail="sample not found")
    return {"id": row.id, "name": row.name, "payload": json.loads(row.payload_json)}
