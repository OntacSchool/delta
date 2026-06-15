from __future__ import annotations

import json
from datetime import datetime
from typing import Optional

from sqlmodel import Session, select

from .models import Goal, Plan, ProjectContext, Step, StepEvent


# --- goals -----------------------------------------------------------------

def create_goal(session: Session, goal_text: str, target_dir: str, options: dict) -> Goal:
    goal = Goal(
        goal_text=goal_text,
        target_dir=target_dir,
        status="created",
        options_json=json.dumps(options or {}),
    )
    session.add(goal)
    session.flush()
    return goal


def get_goal(session: Session, goal_id: int) -> Optional[Goal]:
    return session.get(Goal, goal_id)


def list_goals(session: Session, limit: int = 100) -> list[Goal]:
    stmt = select(Goal).order_by(Goal.created_at.desc()).limit(limit)
    return list(session.exec(stmt).all())


def set_goal_status(session: Session, goal_id: int, status: str) -> None:
    goal = session.get(Goal, goal_id)
    if goal:
        goal.status = status
        session.add(goal)
        session.flush()


# --- plans -----------------------------------------------------------------

def save_plan(session: Session, goal_id: int, summary: str, raw: str) -> Plan:
    plan = Plan(goal_id=goal_id, summary=summary, raw_planner_output=raw)
    session.add(plan)
    session.flush()
    return plan


def get_plan_for_goal(session: Session, goal_id: int) -> Optional[Plan]:
    stmt = select(Plan).where(Plan.goal_id == goal_id).order_by(Plan.created_at.desc())
    return session.exec(stmt).first()


# --- steps -----------------------------------------------------------------

def add_step(session: Session, goal_id: int, plan_id: int, seq: int, title: str, detail: str) -> Step:
    step = Step(goal_id=goal_id, plan_id=plan_id, seq=seq, title=title, detail=detail)
    session.add(step)
    session.flush()
    return step


def list_steps(session: Session, goal_id: int) -> list[Step]:
    stmt = select(Step).where(Step.goal_id == goal_id).order_by(Step.seq)
    return list(session.exec(stmt).all())


def update_step(session: Session, step_id: int, **fields) -> None:
    step = session.get(Step, step_id)
    if not step:
        return
    for key, value in fields.items():
        setattr(step, key, value)
    session.add(step)
    session.flush()


# --- events ----------------------------------------------------------------

def append_event(session: Session, step_id: int, event_type: str, payload: dict) -> StepEvent:
    event = StepEvent(
        step_id=step_id,
        event_type=event_type,
        payload_json=json.dumps(payload, ensure_ascii=False),
    )
    session.add(event)
    session.flush()
    return event


def list_events(session: Session, step_id: int) -> list[StepEvent]:
    stmt = select(StepEvent).where(StepEvent.step_id == step_id).order_by(StepEvent.ts, StepEvent.id)
    return list(session.exec(stmt).all())


# --- project context (memory) ---------------------------------------------

def upsert_project_context(session: Session, target_dir: str, goal_id: int, summary: dict) -> ProjectContext:
    ctx = session.get(ProjectContext, target_dir)
    if ctx is None:
        ctx = ProjectContext(target_dir=target_dir)
    ctx.last_goal_id = goal_id
    ctx.summary_json = json.dumps(summary, ensure_ascii=False)
    ctx.updated_at = datetime.utcnow()
    session.add(ctx)
    session.flush()
    return ctx


def get_project_context(session: Session, target_dir: str) -> Optional[ProjectContext]:
    return session.get(ProjectContext, target_dir)


def list_project_contexts(session: Session) -> list[ProjectContext]:
    stmt = select(ProjectContext).order_by(ProjectContext.updated_at.desc())
    return list(session.exec(stmt).all())
