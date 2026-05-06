from __future__ import annotations

from ..llm.base import RouterEngine
from ..schemas.routing import ClassResult
from ..schemas.task import TaskRequest


def classify(task: TaskRequest, engine: RouterEngine) -> ClassResult:
    return engine.classify(task)
