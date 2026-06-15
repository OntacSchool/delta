from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GoalCreate(BaseModel):
    goal: str = Field(min_length=1)
    target_dir: str = Field(min_length=1)
    options: dict = Field(default_factory=dict)


class StepOut(BaseModel):
    id: int
    seq: int
    title: str
    detail: str
    status: str
    result_summary: str = ""
    diff_text: str = ""
    model_used: str = ""
    error: str = ""


class PlanStep(BaseModel):
    """A planner-produced step (pre-persistence)."""

    title: str
    detail: str
    files_hint: list[str] = Field(default_factory=list)


class PlanOut(BaseModel):
    plan_id: Optional[int] = None
    summary: str = ""
    steps: list[StepOut] = Field(default_factory=list)


class GoalOut(BaseModel):
    id: int
    created_at: datetime
    goal_text: str
    target_dir: str
    status: str
    options: dict = Field(default_factory=dict)


class GoalDetail(GoalOut):
    plan: Optional[PlanOut] = None
