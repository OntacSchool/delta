"""Anthropic-backed engine.

Calls Claude Sonnet (default routing model) with the CORE_ROUTING_PROMPT.
Caches responses by request hash so demos are reproducible.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from ..core.config import get_settings
from ..core.logging import get_logger
from ..routing.prompts import CORE_ROUTING_PROMPT, DECOMPOSITION_PROMPT
from ..schemas.routing import Category, ClassResult, RiskScore, Tier, WorkflowStep
from ..schemas.task import TaskRequest
from .base import RouterEngine
from .mock_engine import MockEngine

logger = get_logger(__name__)


def _hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


class AnthropicEngine(RouterEngine):
    name = "anthropic"

    def __init__(self, model: str = "claude-sonnet-4-6") -> None:
        self.model = model
        self._cache: dict[str, dict[str, Any]] = {}
        self._mock = MockEngine()
        try:
            import anthropic  # type: ignore
        except Exception as e:  # pragma: no cover
            logger.warning("anthropic SDK not available, falling back to mock: %s", e)
            self._client = None
            return
        api_key = get_settings().anthropic_api_key
        if not api_key:
            logger.warning("ANTHROPIC_API_KEY missing, falling back to mock")
            self._client = None
            return
        self._client = anthropic.Anthropic(api_key=api_key)

    def _call(self, prompt: str, task: TaskRequest, kind: str) -> dict | None:
        if self._client is None:
            return None
        key = _hash({"kind": kind, "prompt": prompt, "task": task.model_dump()})
        if key in self._cache:
            return self._cache[key]
        try:
            user_msg = (
                f"Task title: {task.task_title}\n"
                f"Description: {task.task_description}\n"
                f"Audience: {task.audience}\n"
                f"Realtime required: {task.realtime_required}\n"
                f"Flags: {task.flags.model_dump()}\n"
                f"Input text (truncated): {task.input_text[:4000]}\n"
                "Return JSON only."
            )
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=1500,
                temperature=0.0,
                system=prompt,
                messages=[{"role": "user", "content": user_msg}],
            )
            text = resp.content[0].text  # type: ignore[attr-defined]
            data = json.loads(text)
        except Exception as e:
            logger.warning("anthropic call failed (%s), falling back: %s", kind, e)
            return None
        self._cache[key] = data
        return data

    def classify(self, task: TaskRequest) -> ClassResult:
        data = self._call(CORE_ROUTING_PROMPT, task, "classify")
        if not data:
            return self._mock.classify(task)
        try:
            return ClassResult(
                category=Category(data.get("task_category", "summarization")),
                confidence=float(data.get("confidence", 0.7)),
                rationale=str(data.get("rationale", "anthropic classification")),
            )
        except Exception:
            return self._mock.classify(task)

    def score(self, task: TaskRequest, category: Category) -> RiskScore:
        data = self._call(CORE_ROUTING_PROMPT, task, "score")
        if not data:
            return self._mock.score(task, category)
        try:
            scores = data.get("scores", {})
            return RiskScore(
                complexity=int(scores.get("complexity", 1)),
                ambiguity=int(scores.get("ambiguity", 1)),
                failure_cost=int(scores.get("failure_cost", 1)),
                novelty=int(scores.get("novelty", 1)),
                quality_requirement=int(scores.get("quality_requirement", 1)),
            )
        except Exception:
            return self._mock.score(task, category)

    def decompose(self, task: TaskRequest, category: Category) -> list[WorkflowStep]:
        data = self._call(DECOMPOSITION_PROMPT, task, "decompose")
        if not data or "workflow_steps" not in data:
            return self._mock.decompose(task, category)
        steps = []
        for s in data["workflow_steps"]:
            try:
                steps.append(
                    WorkflowStep(
                        name=str(s.get("step_name", "step")),
                        model_tier=Tier(s.get("recommended_model_tier", "sonnet")),
                        est_input_tokens=int(s.get("est_input_tokens", 400)),
                        est_output_tokens=int(s.get("est_output_tokens", 400)),
                        cacheable=bool(s.get("cacheable", False)),
                        batchable=bool(s.get("batchable", False)),
                        reason=str(s.get("reason", "")),
                    )
                )
            except Exception:
                continue
        return steps or self._mock.decompose(task, category)
