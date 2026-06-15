from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session
from sse_starlette.sse import EventSourceResponse

from ..core.config import get_settings
from ..storage import repos
from ..storage.db import get_session
from ..streaming.sse import registry

router = APIRouter(tags=["run"])


@router.post("/goals/{goal_id}/run")
async def start_run(goal_id: int, session: Session = Depends(get_session)) -> dict:
    goal = repos.get_goal(session, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    settings = get_settings()
    try:
        run = registry.start(goal_id, max_concurrent=settings.max_concurrent_runs)
    except RuntimeError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return {"run_id": run.run_id, "goal_id": goal_id}


@router.get("/runs/{run_id}/stream")
async def stream_run(run_id: str):
    if registry.get(run_id) is None:
        raise HTTPException(status_code=404, detail="unknown run_id")
    return EventSourceResponse(registry.stream(run_id))


@router.post("/runs/{run_id}/stop")
def stop_run(run_id: str) -> dict:
    if not registry.stop(run_id):
        raise HTTPException(status_code=404, detail="unknown run_id")
    return {"stopped": True, "run_id": run_id}
