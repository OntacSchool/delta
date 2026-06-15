from __future__ import annotations

from functools import lru_cache

from ..core.config import get_settings
from .base import OpenCodeClient
from .mock_client import MockOpenCodeClient


@lru_cache(maxsize=4)
def _get_client_cached(mode: str) -> OpenCodeClient:
    if mode == "real":
        from .cli_client import CliOpenCodeClient

        return CliOpenCodeClient()
    return MockOpenCodeClient()


def get_opencode_client(override: str | None = None) -> OpenCodeClient:
    """Return the active OpenCode client. Falls back to mock when unavailable."""
    mode = (override or get_settings().effective_mode() or "mock").lower()
    return _get_client_cached(mode)
