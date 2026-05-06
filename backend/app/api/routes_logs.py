from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from ..storage.db import get_session
from ..storage.repos import get_log, list_logs


router = APIRouter(prefix="/logs", tags=["logs"])


def _summary(row) -> dict:
    cost = json.loads(row.cost_json or "{}")
    return {
        "id": row.id,
        "created_at": row.created_at.isoformat(),
        "task_title": row.task_title,
        "category": row.category,
        "tier": row.tier,
        "model_id": row.model_id,
        "total_cost_usd": cost.get("total_cost_usd", 0.0),
        "engine_used": row.engine_used,
    }


@router.get("")
def list_endpoint(
    limit: int = Query(default=100, ge=1, le=1000),
    category: str | None = Query(default=None),
    tier: str | None = Query(default=None),
    since_days: int | None = Query(default=None, ge=0),
    session: Session = Depends(get_session),
) -> list[dict]:
    rows = list_logs(
        session, limit=limit, category=category, tier=tier, since_days=since_days
    )
    return [_summary(r) for r in rows]


@router.get("/{log_id}")
def get_one(log_id: int, session: Session = Depends(get_session)) -> dict:
    row = get_log(session, log_id)
    if not row:
        raise HTTPException(status_code=404, detail="log not found")
    return {
        **_summary(row),
        "task_text": row.task_text,
        "score": json.loads(row.score_json or "{}"),
        "verdict": json.loads(row.verdict_json or "{}"),
        "steps": json.loads(row.steps_json or "[]"),
        "cost": json.loads(row.cost_json or "{}"),
        "explanation": json.loads(row.explanation_json or "[]"),
    }
