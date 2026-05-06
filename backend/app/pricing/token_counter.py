"""Token counter with tiktoken primary path + char/4 fallback.

We deliberately avoid Anthropic's count_tokens API in the pilot to keep the
mock engine usable offline. tiktoken's cl100k_base is within ~10-15% of
Claude's tokenizer for typical prompts and gives stable relative cost numbers.
"""

from __future__ import annotations

from functools import lru_cache

try:
    import tiktoken  # type: ignore

    _TIKTOKEN_AVAILABLE = True
except Exception:  # pragma: no cover - optional dep
    _TIKTOKEN_AVAILABLE = False


@lru_cache(maxsize=1)
def _encoder():
    if not _TIKTOKEN_AVAILABLE:
        return None
    try:
        return tiktoken.get_encoding("cl100k_base")
    except Exception:  # pragma: no cover
        return None


def count_tokens(text: str) -> int:
    """Approximate token count. Falls back to chars/4+1 if tiktoken missing."""
    if not text:
        return 0
    enc = _encoder()
    if enc is not None:
        try:
            return len(enc.encode(text))
        except Exception:
            pass
    return max(1, len(text) // 4 + 1)


def estimate_output_tokens(expected_output_length: int | None, fallback: int = 400) -> int:
    """Heuristic: if user gave expected length in chars/words, convert; else use fallback."""
    if expected_output_length is None or expected_output_length <= 0:
        return fallback
    # treat expected_output_length as approximate words → ~1.3 tokens/word
    return max(50, int(expected_output_length * 1.3))
