"""LiteLLM-backed engine: routes through litellm.completion for multi-provider."""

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


class LiteLLMEngine(RouterEngine):
    name = "litellm"

    def __init__(self, model: str | None = None) -> None:
        settings = get_settings()
        # Prefer Anthropic if key present, else OpenAI
        if model:
            self.model = model
        elif settings.anthropic_api_key:
            self.model = "anthropic/claude-sonnet-4-6"
        elif settings.openai_api_key:
            self.model = "openai/gpt-4o-mini"
        else:
            self.model = "openai/gpt-4o-mini"
        self._cache: dict[str, dict[str, Any]] = {}
        self._mock = MockEngine()
        try:
            import litellm  # type: ignore  # noqa: F401

            self._available = True
        except Exception as e:  # pragma: no cover
            logger.warning("litellm not available: %s", e)
            self._available = False

    def _call(self, system_prompt: str, task: TaskRequest, kind: str) -> dict | None:
        if not self._available:
            return None
        key = _hash({"kind": kind, "model": self.model, "task": task.model_dump()})
        if key in self._cache:
            return self._cache[key]
        try:
            import litellm  # type: ignore

            user_msg = (
                f"Task title: {task.task_title}\n"
                f"Description: {task.task_description}\n"
                f"Audience: {task.audience}\n"
                f"Realtime required: {task.realtime_required}\n"
                f"Flags: {task.flags.model_dump()}\n"
                f"Input text (truncated): {task.input_text[:4000]}\n"
                "Return JSON only."
            )
            resp = litellm.completion(
                model=self.model,
                temperature=0.0,
                max_tokens=1500,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_msg},
                ],
            )
            text = resp["choices"][0]["message"]["content"]
            data = json.loads(text)
        except Exception as e:
            logger.warning("litellm call failed (%s): %s", kind, e)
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
                rationale=str(data.get("rationale", "litellm classification")),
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
