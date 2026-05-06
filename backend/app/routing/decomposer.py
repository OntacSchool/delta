from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..core.config import get_settings
from ..llm.base import RouterEngine
from ..pricing.token_counter import count_tokens, estimate_output_tokens
from ..schemas.routing import Category, Tier, WorkflowStep
from ..schemas.task import TaskRequest


def _load_templates() -> dict[str, list[dict[str, Any]]]:
    path: Path = get_settings().data_dir / "workflows.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _scaled_tokens(template_step: dict[str, Any], task_input_tokens: int) -> tuple[int, int]:
    """Scale template token estimates based on actual input size.

    Templates store relative token sizes; we scale the largest input step
    proportionally to the real input length.
    """
    base_in = int(template_step.get("est_input_tokens", 400))
    base_out = int(template_step.get("est_output_tokens", 400))
    if template_step.get("scale_with_input"):
        # use actual input tokens (capped) for steps that consume the raw doc
        return max(base_in, min(task_input_tokens, 50_000)), base_out
    return base_in, base_out


def decompose(
    task: TaskRequest,
    category: Category,
    engine: RouterEngine,
    *,
    templates: dict[str, list[dict[str, Any]]] | None = None,
) -> list[WorkflowStep]:
    """Look up a workflow template for the category. Fallback to engine."""
    tpl_map = templates if templates is not None else _load_templates()
    template = tpl_map.get(category.value)
    if not template:
        return engine.decompose(task, category)

    in_tokens = count_tokens(task.input_text) + count_tokens(task.task_description)
    fallback_out = estimate_output_tokens(task.expected_output_length)
    steps: list[WorkflowStep] = []
    for raw in template:
        try:
            tier = Tier(raw.get("tier", "sonnet"))
        except ValueError:
            tier = Tier.sonnet
        in_t, out_t = _scaled_tokens(raw, in_tokens)
        if out_t <= 0:
            out_t = fallback_out
        steps.append(
            WorkflowStep(
                name=raw.get("name", "step"),
                model_tier=tier,
                est_input_tokens=in_t,
                est_output_tokens=out_t,
                cacheable=bool(raw.get("cacheable", False)),
                batchable=bool(raw.get("batchable", False)) and not task.realtime_required,
                reason=raw.get("reason", ""),
            )
        )
    return steps
