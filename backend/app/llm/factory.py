from __future__ import annotations

from functools import lru_cache

from ..core.config import get_settings
from .base import RouterEngine
from .mock_engine import MockEngine


@lru_cache(maxsize=4)
def _get_engine_cached(name: str) -> RouterEngine:
    if name == "anthropic":
        from .anthropic_engine import AnthropicEngine

        return AnthropicEngine()
    if name == "litellm":
        from .litellm_engine import LiteLLMEngine

        return LiteLLMEngine()
    return MockEngine()


def get_engine(override: str | None = None) -> RouterEngine:
    """Returns the active engine. Falls back to mock on missing keys."""
    name = (override or get_settings().effective_engine() or "mock").lower()
    return _get_engine_cached(name)
