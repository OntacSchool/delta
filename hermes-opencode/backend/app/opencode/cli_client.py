"""Real OpenCode CLI client.

Drives the `opencode` binary as an async subprocess. All model calls flow through
OpenCode, which is authenticated via the user's Codex subscription using the
`opencode-openai-codex-auth` plugin, so this client never handles API keys.
"""

from __future__ import annotations

import asyncio
import os
import signal
from typing import AsyncIterator, Optional

from ..core.config import get_settings
from ..core.logging import get_logger
from ..schemas.stream import StreamEvent
from .base import AuthStatus, OpenCodeClient
from .events import parse_line

logger = get_logger(__name__)


class CliOpenCodeClient(OpenCodeClient):
    name = "cli"

    def __init__(self) -> None:
        settings = get_settings()
        self._bin = settings.opencode_bin
        self._default_model = settings.opencode_model
        self._timeout = settings.step_timeout_sec

    async def stream_run(
        self,
        prompt: str,
        cwd: str,
        model: Optional[str] = None,
        attach_files: Optional[list[str]] = None,
    ) -> AsyncIterator[StreamEvent]:
        argv = [self._bin, "run", prompt, "--model", model or self._default_model]
        for path in attach_files or []:
            argv += ["-f", path]

        # Start in its own process group so we can kill the whole tree on timeout.
        proc = await asyncio.create_subprocess_exec(
            *argv,
            cwd=cwd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            start_new_session=True,
            env=os.environ.copy(),
        )

        assert proc.stdout is not None
        try:
            while True:
                try:
                    raw = await asyncio.wait_for(proc.stdout.readline(), timeout=self._timeout)
                except asyncio.TimeoutError:
                    self._terminate(proc)
                    yield StreamEvent(
                        type="error",
                        text=f"Step timed out after {self._timeout}s",
                        payload={"kind": "timeout"},
                    )
                    break
                if not raw:
                    break
                event = parse_line(raw.decode("utf-8", errors="replace"))
                if event is not None:
                    yield event

            code = await proc.wait()
            if code not in (0, None):
                yield StreamEvent(
                    type="error",
                    text=f"opencode exited with code {code}",
                    payload={"kind": "exit", "code": code},
                )
        except asyncio.CancelledError:
            self._terminate(proc)
            raise

    @staticmethod
    def _terminate(proc: asyncio.subprocess.Process) -> None:
        if proc.returncode is not None:
            return
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            try:
                proc.terminate()
            except ProcessLookupError:
                pass

    async def auth_status(self) -> AuthStatus:
        version = await self._capture([self._bin, "--version"])
        if version is None:
            return AuthStatus(
                mode="real",
                available=False,
                authenticated=False,
                detail=f"'{self._bin}' not found. Install with: npm i -g opencode-ai",
            )
        auth_list = await self._capture([self._bin, "auth", "list"]) or ""
        authenticated = bool(auth_list.strip()) and "no " not in auth_list.lower()[:40]
        providers = [
            ln.strip()
            for ln in auth_list.splitlines()
            if ln.strip() and not ln.lower().startswith("provider")
        ]
        return AuthStatus(
            mode="real",
            available=True,
            authenticated=authenticated,
            version=version.strip(),
            providers=providers,
            detail="" if authenticated else "Run: opencode auth login (choose ChatGPT/Codex)",
        )

    async def _capture(self, argv: list[str]) -> Optional[str]:
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError:
            return None
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        except asyncio.TimeoutError:
            self._terminate(proc)
            return None
        return out.decode("utf-8", errors="replace")
