from __future__ import annotations

from ..llm.base import RouterEngine
from ..schemas.routing import Category, RiskScore
from ..schemas.task import TaskRequest


def score(task: TaskRequest, category: Category, engine: RouterEngine) -> RiskScore:
    return engine.score(task, category)
