from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from sqlmodel import Session

from ..storage import repos
from ..storage.db import get_session

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("")
def list_memory(session: Session = Depends(get_session)) -> list[dict]:
    contexts = repos.list_project_contexts(session)
    return [
        {
            "target_dir": c.target_dir,
            "last_goal_id": c.last_goal_id,
            "updated_at": c.updated_at.isoformat(),
            "summary": json.loads(c.summary_json or "{}"),
        }
        for c in contexts
    ]
