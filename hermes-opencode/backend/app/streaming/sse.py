"""In-process run registry + SSE plumbing.

A run is an orchestration task pushing StreamEvents onto an asyncio.Queue. The SSE
endpoint drains the queue for a given run_id; a CancelToken lets /stop interrupt it.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

from ..core.logging import get_logger
from ..orchestrator.orchestrator import CancelToken, run_goal
from ..schemas.stream import StreamEvent

logger = get_logger(__name__)

_SENTINEL = object()


@dataclass
class Run:
    run_id: str
    goal_id: int
    queue: "asyncio.Queue" = field(default_factory=asyncio.Queue)
    cancel: CancelToken = field(default_factory=CancelToken)
    task: Optional[asyncio.Task] = None
    done: bool = False


class RunRegistry:
    def __init__(self) -> None:
        self._runs: dict[str, Run] = {}

    def start(self, goal_id: int, max_concurrent: int) -> Run:
        active = sum(1 for r in self._runs.values() if not r.done)
        if active >= max_concurrent:
            raise RuntimeError(f"max concurrent runs reached ({max_concurrent})")
        run_id = uuid.uuid4().hex
        run = Run(run_id=run_id, goal_id=goal_id)
        self._runs[run_id] = run
        run.task = asyncio.create_task(self._drive(run))
        return run

    async def _drive(self, run: Run) -> None:
        try:
            async for event in run_goal(run.goal_id, cancel=run.cancel):
                await run.queue.put(event)
        except asyncio.CancelledError:
            await run.queue.put(StreamEvent(type="run_done", payload={"status": "cancelled"}))
            raise
        except Exception as exc:  # surface orchestration crashes to the stream
            logger.exception("run %s crashed", run.run_id)
            await run.queue.put(StreamEvent(type="error", text=str(exc)))
            await run.queue.put(StreamEvent(type="run_done", payload={"status": "failed"}))
        finally:
            run.done = True
            await run.queue.put(_SENTINEL)

    def get(self, run_id: str) -> Optional[Run]:
        return self._runs.get(run_id)

    def stop(self, run_id: str) -> bool:
        run = self._runs.get(run_id)
        if not run:
            return False
        run.cancel.cancel()
        return True

    async def stream(self, run_id: str) -> AsyncIterator[dict]:
        run = self._runs.get(run_id)
        if not run:
            yield _sse(StreamEvent(type="error", text="unknown run_id"))
            return
        while True:
            try:
                item = await asyncio.wait_for(run.queue.get(), timeout=15)
            except asyncio.TimeoutError:
                # keep-alive comment to defeat idle proxy timeouts
                yield {"event": "ping", "data": "{}"}
                continue
            if item is _SENTINEL:
                yield {"event": "end", "data": "{}"}
                break
            yield _sse(item)


def _sse(event: StreamEvent) -> dict:
    return {"event": event.type, "data": json.dumps(event.model_dump(mode="json"))}


registry = RunRegistry()
