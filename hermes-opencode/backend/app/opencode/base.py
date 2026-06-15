from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

from ..schemas.stream import StreamEvent


@dataclass
class RunResult:
    """Aggregated outcome of a one-shot OpenCode run."""

    ok: bool
    text: str = ""
    events: list[StreamEvent] = field(default_factory=list)
    error: str = ""


@dataclass
class AuthStatus:
    """Result of probing OpenCode auth / availability."""

    mode: str  # "real" | "mock"
    available: bool
    authenticated: bool
    version: str = ""
    providers: list[str] = field(default_factory=list)
    detail: str = ""


class OpenCodeClient(ABC):
    """Abstract client for driving the OpenCode coding agent."""

    name: str = "abstract"

    @abstractmethod
    def stream_run(
        self,
        prompt: str,
        cwd: str,
        model: Optional[str] = None,
        attach_files: Optional[list[str]] = None,
    ) -> AsyncIterator[StreamEvent]:
        """Run a prompt, yielding normalized events as they arrive."""
        ...

    async def run(
        self,
        prompt: str,
        cwd: str,
        model: Optional[str] = None,
        attach_files: Optional[list[str]] = None,
    ) -> RunResult:
        """Run a prompt to completion and return the aggregated result.

        Default implementation drains stream_run; subclasses may override.
        """
        events: list[StreamEvent] = []
        texts: list[str] = []
        error = ""
        ok = True
        async for ev in self.stream_run(prompt, cwd, model=model, attach_files=attach_files):
            events.append(ev)
            if ev.type in ("assistant_message", "log") and ev.text:
                texts.append(ev.text)
            if ev.type == "error":
                ok = False
                error = ev.text or error
        return RunResult(ok=ok, text="\n".join(texts), events=events, error=error)

    @abstractmethod
    async def auth_status(self) -> AuthStatus:
        """Probe availability and authentication state."""
        ...
