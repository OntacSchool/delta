from __future__ import annotations

import pytest

from backend.app.orchestrator.orchestrator import run_goal
from backend.app.storage import repos
from backend.app.storage.db import session_scope


@pytest.mark.asyncio
async def test_full_loop_persists_plan_steps_and_memory(git_repo):
    with session_scope() as session:
        goal = repos.create_goal(session, "add a feature", str(git_repo), {})
        goal_id = goal.id

    types = []
    async for ev in run_goal(goal_id):
        types.append(ev.type)

    assert "plan" in types
    assert "step_start" in types
    assert types[-1] == "run_done"

    with session_scope() as session:
        goal = repos.get_goal(session, goal_id)
        assert goal.status == "done"
        steps = repos.list_steps(session, goal_id)
        assert len(steps) == 3
        assert all(s.status == "done" for s in steps)
        # events were persisted for replay
        events = repos.list_events(session, steps[0].id)
        assert len(events) > 0
        # cross-session memory recorded
        ctx = repos.get_project_context(session, str(git_repo))
        assert ctx is not None
        assert ctx.last_goal_id == goal_id


@pytest.mark.asyncio
async def test_invalid_workspace_fails_cleanly():
    with session_scope() as session:
        goal = repos.create_goal(session, "x", "../escape", {})
        goal_id = goal.id

    types = [ev.type async for ev in run_goal(goal_id)]
    assert "error" in types
    assert types[-1] == "run_done"
    with session_scope() as session:
        assert repos.get_goal(session, goal_id).status == "failed"
