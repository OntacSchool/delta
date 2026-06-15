from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Goal(SQLModel, table=True):
    """A high-level coding goal submitted by the user."""

    __tablename__ = "goals"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    goal_text: str
    target_dir: str = Field(index=True)
    status: str = Field(default="created", index=True)  # created|planned|running|done|failed|cancelled
    options_json: str = Field(default="{}")


class Plan(SQLModel, table=True):
    """A generated decomposition of a goal into ordered steps."""

    __tablename__ = "plans"

    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    summary: str = Field(default="")
    raw_planner_output: str = Field(default="")


class Step(SQLModel, table=True):
    """A single delegated coding step within a plan."""

    __tablename__ = "steps"

    id: Optional[int] = Field(default=None, primary_key=True)
    goal_id: int = Field(index=True, foreign_key="goals.id")
    plan_id: int = Field(foreign_key="plans.id")
    seq: int = 0
    title: str = ""
    detail: str = ""
    status: str = Field(default="pending")  # pending|running|done|failed|skipped
    result_summary: str = Field(default="")
    diff_text: str = Field(default="")
    model_used: str = Field(default="")
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error: str = Field(default="")


class StepEvent(SQLModel, table=True):
    """A streamed event from OpenCode for a step, persisted for replay."""

    __tablename__ = "step_events"

    id: Optional[int] = Field(default=None, primary_key=True)
    step_id: int = Field(index=True, foreign_key="steps.id")
    ts: datetime = Field(default_factory=datetime.utcnow)
    event_type: str = ""
    payload_json: str = Field(default="{}")


class ProjectContext(SQLModel, table=True):
    """Cross-session memory accumulated per target directory."""

    __tablename__ = "project_contexts"

    target_dir: str = Field(primary_key=True)
    last_goal_id: Optional[int] = None
    summary_json: str = Field(default="{}")
    updated_at: datetime = Field(default_factory=datetime.utcnow)
