"""Hermes orchestration loop: plan -> delegate -> remember.

Drives a goal to completion by planning it (via OpenCode), delegating each step
to OpenCode, persisting plans/steps/events, and accumulating cross-session memory.
Yields normalized StreamEvents so the API can forward them over SSE.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import AsyncIterator, Optional

from ..core.logging import get_logger
from ..opencode.factory import get_opencode_client
from ..schemas.stream import StreamEvent
from ..storage import repos
from ..storage.db import session_scope
from ..workspace import manager
from . import delegator
from .planner import generate_plan

logger = get_logger(__name__)


class CancelToken:
    def __init__(self) -> None:
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    @property
    def cancelled(self) -> bool:
        return self._cancelled


async def run_goal(
    goal_id: int,
    cancel: Optional[CancelToken] = None,
) -> AsyncIterator[StreamEvent]:
    cancel = cancel or CancelToken()
    client = get_opencode_client()

    with session_scope() as session:
        goal = repos.get_goal(session, goal_id)
        if goal is None:
            yield StreamEvent(type="error", text=f"goal {goal_id} not found")
            return
        goal_text = goal.goal_text
        target_dir = goal.target_dir
        options = json.loads(goal.options_json or "{}")

    # Validate workspace up front so failures are clear.
    try:
        cwd = manager.resolve_target(target_dir)
    except manager.WorkspaceError as exc:
        with session_scope() as session:
            repos.set_goal_status(session, goal_id, "failed")
        yield StreamEvent(type="error", text=str(exc), payload={"kind": "workspace"})
        yield StreamEvent(type="run_done", payload={"status": "failed"})
        return

    from ..core.config import get_settings

    settings = get_settings()
    max_steps = int(options.get("max_steps", settings.planner_max_steps))
    model = options.get("model", settings.opencode_model)

    # --- plan ---------------------------------------------------------------
    with session_scope() as session:
        repos.set_goal_status(session, goal_id, "running")
        prior = repos.get_project_context(session, target_dir)
        prior_context = prior.summary_json if prior else None

    yield StreamEvent(type="log", text="Planning the goal...")
    plan_steps, raw = await generate_plan(
        client, goal_text, str(cwd), max_steps, prior_context=prior_context
    )

    with session_scope() as session:
        plan = repos.save_plan(
            session,
            goal_id,
            summary=f"{len(plan_steps)} step(s)",
            raw=raw,
        )
        plan_id = plan.id
        persisted = []
        for seq, ps in enumerate(plan_steps):
            step = repos.add_step(session, goal_id, plan_id, seq, ps.title, ps.detail)
            persisted.append((step.id, ps.title, ps.detail))

    yield StreamEvent(
        type="plan",
        text=f"{len(plan_steps)} steps",
        payload={
            "plan_id": plan_id,
            "steps": [
                {"id": sid, "seq": i, "title": t, "detail": d}
                for i, (sid, t, d) in enumerate(persisted)
            ],
        },
    )

    # --- delegate -----------------------------------------------------------
    summaries: list[str] = []
    overall_status = "done"
    for seq, (step_id, title, detail) in enumerate(persisted):
        if cancel.cancelled:
            overall_status = "cancelled"
            with session_scope() as session:
                repos.update_step(session, step_id, status="skipped")
            break

        with session_scope() as session:
            repos.update_step(
                session, step_id, status="running", started_at=datetime.utcnow(), model_used=model
            )
        yield StreamEvent(type="step_start", step_id=step_id, seq=seq, text=title)

        outcome = None
        async for ev in delegator.run_step(
            client, goal_text, title, detail, summaries, cwd, model
        ):
            if ev.type == "step_done":
                outcome = delegator.finalize(ev)
                continue
            ev.step_id = step_id
            ev.seq = seq
            with session_scope() as session:
                repos.append_event(session, step_id, ev.type, ev.payload or {"text": ev.text})
            yield ev

        outcome = outcome or delegator.finalize(
            StreamEvent(type="step_done", payload={"status": "failed", "error": "no result"})
        )
        with session_scope() as session:
            repos.update_step(
                session,
                step_id,
                status=outcome.status,
                result_summary=outcome.summary,
                diff_text=outcome.diff,
                error=outcome.error,
                finished_at=datetime.utcnow(),
            )
        if outcome.summary:
            summaries.append(f"{title}: {outcome.summary}")

        yield StreamEvent(
            type="step_done",
            step_id=step_id,
            seq=seq,
            text=outcome.summary,
            payload={"status": outcome.status, "diff": outcome.diff, "error": outcome.error},
        )

        if outcome.status == "failed":
            overall_status = "failed"
            break

    # --- remember -----------------------------------------------------------
    with session_scope() as session:
        repos.set_goal_status(session, goal_id, overall_status)
        repos.upsert_project_context(
            session,
            target_dir,
            goal_id,
            summary={
                "last_goal": goal_text,
                "last_status": overall_status,
                "recent_steps": summaries[-10:],
                "updated_at": datetime.utcnow().isoformat(),
            },
        )

    yield StreamEvent(type="run_done", payload={"status": overall_status})
