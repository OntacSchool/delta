"""Planner: turn a goal into an ordered list of steps via OpenCode itself.

Because the only available model is the Codex subscription (reached through
OpenCode), planning is done by invoking OpenCode with a strict JSON-only prompt
and robustly parsing the result.
"""

from __future__ import annotations

import json
from typing import Optional

from ..core.logging import get_logger
from ..opencode.base import OpenCodeClient
from ..schemas.goal import PlanStep
from .prompts import planning_prompt

logger = get_logger(__name__)


async def generate_plan(
    client: OpenCodeClient,
    goal: str,
    cwd: str,
    max_steps: int,
    prior_context: Optional[str] = None,
) -> tuple[list[PlanStep], str]:
    """Return (steps, raw_output). Falls back to a single step on parse failure."""
    prompt = planning_prompt(goal, max_steps, prior_context)
    result = await client.run(prompt, cwd=cwd)
    raw = _best_text(result.text, result)
    steps = _parse_steps(raw, max_steps)
    if not steps:
        logger.warning("planner produced no parseable steps; using single-step fallback")
        steps = [PlanStep(title="Complete the goal", detail=goal, files_hint=[])]
    return steps, raw


def _best_text(text: str, result) -> str:
    # Prefer the last assistant message: log lines mixed into the aggregate text
    # can contain stray brackets that defeat JSON extraction.
    for ev in reversed(result.events):
        if ev.type == "assistant_message" and ev.text:
            return ev.text
    return text


def _parse_steps(raw: str, max_steps: int) -> list[PlanStep]:
    payload = _extract_json_array(raw)
    if payload is None:
        return []
    steps: list[PlanStep] = []
    for item in payload[:max_steps]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        detail = str(item.get("detail") or "").strip()
        if not (title or detail):
            continue
        files_hint = item.get("files_hint") or []
        if not isinstance(files_hint, list):
            files_hint = []
        steps.append(
            PlanStep(
                title=title or detail[:60],
                detail=detail or title,
                files_hint=[str(f) for f in files_hint],
            )
        )
    return steps


def _extract_json_array(raw: str) -> Optional[list]:
    if not raw:
        return None
    text = raw.strip()
    # Strip markdown code fences if present.
    if text.startswith("```"):
        text = text.strip("`")
        if "\n" in text:
            text = text.split("\n", 1)[1]
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end == -1 or end < start:
        return None
    snippet = text[start : end + 1]
    try:
        parsed = json.loads(snippet)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, list) else None
