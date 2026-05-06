from __future__ import annotations

from abc import ABC, abstractmethod

from ..schemas.routing import Category, ClassResult, RiskScore, WorkflowStep
from ..schemas.task import TaskRequest


class RouterEngine(ABC):
    """Abstract engine: provides classification, scoring, decomposition, evaluation."""

    name: str = "abstract"

    @abstractmethod
    def classify(self, task: TaskRequest) -> ClassResult: ...

    @abstractmethod
    def score(self, task: TaskRequest, category: Category) -> RiskScore: ...

    @abstractmethod
    def decompose(self, task: TaskRequest, category: Category) -> list[WorkflowStep]: ...

    def evaluate(self, decision_payload: dict) -> dict:
        """Optional: route quality evaluation. Default no-op."""
        return {
            "routing_quality_score": 4,
            "over_routed": False,
            "under_routed": False,
            "missing_risks": [],
            "recommended_change": "",
            "final_decision": "approve",
        }
