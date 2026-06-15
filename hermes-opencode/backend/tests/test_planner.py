from __future__ import annotations

import pytest

from backend.app.opencode.mock_client import MockOpenCodeClient
from backend.app.orchestrator.planner import _extract_json_array, generate_plan


def test_extract_json_array_strips_fences():
    raw = '```json\n[{"title": "a", "detail": "b"}]\n```'
    parsed = _extract_json_array(raw)
    assert parsed == [{"title": "a", "detail": "b"}]


def test_extract_json_array_handles_surrounding_prose():
    raw = 'Here is the plan: [{"title": "x", "detail": "y"}] done.'
    assert _extract_json_array(raw) == [{"title": "x", "detail": "y"}]


def test_extract_json_array_returns_none_on_garbage():
    assert _extract_json_array("no array here") is None


@pytest.mark.asyncio
async def test_generate_plan_with_mock(tmp_path):
    client = MockOpenCodeClient()
    steps, raw = await generate_plan(client, "build a feature", str(tmp_path), max_steps=8)
    assert len(steps) == 3
    assert steps[0].title
    assert raw


@pytest.mark.asyncio
async def test_generate_plan_fallback_on_empty(monkeypatch, tmp_path):
    client = MockOpenCodeClient()

    async def empty_run(*args, **kwargs):
        from backend.app.opencode.base import RunResult

        return RunResult(ok=True, text="not json at all")

    monkeypatch.setattr(client, "run", empty_run)
    steps, _ = await generate_plan(client, "the goal", str(tmp_path), max_steps=8)
    assert len(steps) == 1
    assert steps[0].detail == "the goal"
