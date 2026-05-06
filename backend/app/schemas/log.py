from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    id: int
    created_at: datetime
    task_title: str
    category: str
    tier: str
    model_id: str
    total_cost_usd: float
    engine_used: str


class LogDetail(LogEntry):
    task_text: str
    score: dict[str, Any]
    verdict: dict[str, Any]
    steps: list[dict[str, Any]]
    cost: dict[str, Any]
    explanation: list[str]


class LogQuery(BaseModel):
    limit: int = Field(default=100, ge=1, le=1000)
    category: Optional[str] = None
    tier: Optional[str] = None
    since_days: Optional[int] = Field(default=None, ge=0)
