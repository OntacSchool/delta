from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..schemas.goal import GoalCreate, GoalDetail, GoalOut, PlanOut, StepOut
from ..storage import repos
from ..storage.db import get_session
from ..workspace import manager

router = APIRouter(prefix="/goals", tags=["goals"])


def _goal_out(goal) -> GoalOut:
    return GoalOut(
        id=goal.id,
        created_at=goal.created_at,
        goal_text=goal.goal_text,
        target_dir=goal.target_dir,
        status=goal.status,
        options=json.loads(goal.options_json or "{}"),
    )


def _step_out(step) -> StepOut:
    return StepOut(
        id=step.id,
        seq=step.seq,
        title=step.title,
        detail=step.detail,
        status=step.status,
        result_summary=step.result_summary,
        diff_text=step.diff_text,
        model_used=step.model_used,
        error=step.error,
    )


@router.post("", response_model=GoalOut)
def create_goal(body: GoalCreate, session: Session = Depends(get_session)) -> GoalOut:
    # Validate the target dir early so the user gets immediate feedback.
    try:
        manager.resolve_target(body.target_dir)
    except manager.WorkspaceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    goal = repos.create_goal(session, body.goal, body.target_dir, body.options)
    return _goal_out(goal)


@router.get("", response_model=list[GoalOut])
def list_goals(session: Session = Depends(get_session)) -> list[GoalOut]:
    return [_goal_out(g) for g in repos.list_goals(session)]


@router.get("/{goal_id}", response_model=GoalDetail)
def get_goal(goal_id: int, session: Session = Depends(get_session)) -> GoalDetail:
    goal = repos.get_goal(session, goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    plan = repos.get_plan_for_goal(session, goal_id)
    plan_out = None
    if plan is not None:
        steps = repos.list_steps(session, goal_id)
        plan_out = PlanOut(
            plan_id=plan.id,
            summary=plan.summary,
            steps=[_step_out(s) for s in steps],
        )
    detail = _goal_out(goal).model_dump()
    detail["plan"] = plan_out.model_dump() if plan_out else None
    return GoalDetail(**detail)
