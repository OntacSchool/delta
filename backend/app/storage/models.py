from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Pricing(SQLModel, table=True):
    __tablename__ = "pricing"

    model_id: str = Field(primary_key=True)
    tier: str
    input_per_mtok: float
    output_per_mtok: float
    cache_read_per_mtok: float = 0.0
    batch_discount: float = 0.0
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Rule(SQLModel, table=True):
    __tablename__ = "rules"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    when_json: str
    then_json: str
    enabled: bool = True
    priority: int = 100


class Threshold(SQLModel, table=True):
    __tablename__ = "thresholds"

    key: str = Field(primary_key=True)
    value_json: str


class RouteLog(SQLModel, table=True):
    __tablename__ = "route_logs"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    task_title: str
    task_text: str
    category: str = Field(index=True)
    score_json: str
    verdict_json: str
    tier: str = Field(index=True)
    model_id: str
    steps_json: str
    cost_json: str
    explanation_json: str
    engine_used: str


class Sample(SQLModel, table=True):
    __tablename__ = "samples"

    id: str = Field(primary_key=True)
    name: str
    payload_json: str
