"""Delegator: execute a single step by streaming an OpenCode run."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator

from ..opencode.base import OpenCodeClient
from ..opencode.events import is_auth_error
from ..schemas.stream import StreamEvent
from ..workspace import manager
from .prompts import step_prompt


@dataclass
class StepOutcome:
    status: str  # done|failed
    summary: str = ""
    diff: str = ""
    error: str = ""
    model_used: str = ""
    events: list[StreamEvent] = field(default_factory=list)


async def run_step(
    client: OpenCodeClient,
    goal: str,
    step_title: str,
    step_detail: str,
    prior_summaries: list[str],
    cwd: Path,
    model: str,
) -> AsyncIterator[StreamEvent]:
    """Stream a step's events. The final event is a 'step_done' carrying the outcome.

    Consumers read intermediate events for live display and use the terminal
    step_done payload (parsed into StepOutcome via finalize) to persist results.
    """
    prompt = step_prompt(goal, step_title, step_detail, prior_summaries)
    summaries: list[str] = []
    error = ""
    status = "done"

    async for ev in client.stream_run(prompt, cwd=str(cwd), model=model):
        if ev.type == "assistant_message" and ev.text:
            summaries.append(ev.text)
        if ev.type == "error":
            status = "failed"
            error = ev.text
            if is_auth_error(ev):
                error = f"{ev.text} (run: opencode auth login)"
        yield ev

    diff = manager.capture_diff(cwd)
    summary = summaries[-1] if summaries else ""
    yield StreamEvent(
        type="step_done",
        text=summary,
        payload={
            "status": status,
            "summary": summary,
            "diff": diff,
            "error": error,
            "model_used": model,
        },
    )


def finalize(done_event: StreamEvent) -> StepOutcome:
    p = done_event.payload
    return StepOutcome(
        status=p.get("status", "done"),
        summary=p.get("summary", ""),
        diff=p.get("diff", ""),
        error=p.get("error", ""),
        model_used=p.get("model_used", ""),
    )
