"""Scripted OpenCode client.

Emits deterministic plan + step events without invoking any external process or
Codex subscription. This is the default for local dev, tests, and CI, and the
analog of the existing repo's MockEngine: stable output so the whole UI and
orchestration loop can be exercised offline.
"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator, Optional

from ..schemas.stream import StreamEvent
from .base import AuthStatus, OpenCodeClient


# Small delay so the frontend visibly streams; kept tiny for fast tests.
_TICK = 0.01


class MockOpenCodeClient(OpenCodeClient):
    name = "mock"

    async def stream_run(
        self,
        prompt: str,
        cwd: str,
        model: Optional[str] = None,
        attach_files: Optional[list[str]] = None,
    ) -> AsyncIterator[StreamEvent]:
        is_planning = "JSON array" in prompt or "planning agent" in prompt.lower()
        if is_planning:
            async for ev in self._plan_stream(prompt):
                yield ev
        else:
            async for ev in self._work_stream(prompt, cwd):
                yield ev

    async def _plan_stream(self, prompt: str) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(type="log", text="[mock] planning the goal")
        await asyncio.sleep(_TICK)
        steps = [
            {
                "title": "Inspect the codebase",
                "detail": "Survey existing files relevant to the goal and note entry points.",
                "files_hint": ["README.md"],
            },
            {
                "title": "Implement the change",
                "detail": "Apply the core code change required to satisfy the goal.",
                "files_hint": [],
            },
            {
                "title": "Verify",
                "detail": "Run or reason about tests to confirm the change works.",
                "files_hint": [],
            },
        ]
        # The planner expects ONLY a JSON array in the assistant message text.
        yield StreamEvent(type="assistant_message", text=json.dumps(steps))

    async def _work_stream(self, prompt: str, cwd: str) -> AsyncIterator[StreamEvent]:
        yield StreamEvent(type="log", text=f"[mock] working in {cwd}")
        await asyncio.sleep(_TICK)
        yield StreamEvent(type="tool_call", text="read(README.md)", payload={"tool": "read"})
        await asyncio.sleep(_TICK)
        yield StreamEvent(
            type="file_edit",
            text="edit(NOTES.md)",
            payload={"tool": "edit", "file": "NOTES.md"},
        )
        await asyncio.sleep(_TICK)
        yield StreamEvent(
            type="diff",
            text="--- a/NOTES.md\n+++ b/NOTES.md\n@@\n+mock change\n",
            payload={"file": "NOTES.md"},
        )
        await asyncio.sleep(_TICK)
        yield StreamEvent(
            type="assistant_message",
            text="[mock] Completed the step and applied a placeholder change.",
        )

    async def auth_status(self) -> AuthStatus:
        return AuthStatus(
            mode="mock",
            available=True,
            authenticated=True,
            version="mock",
            providers=["codex (mock)"],
            detail="Mock client active — no Codex subscription required.",
        )
