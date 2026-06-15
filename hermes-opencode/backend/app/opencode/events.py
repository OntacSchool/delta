from __future__ import annotations

import json
from typing import Optional

from ..schemas.stream import StreamEvent

# Markers OpenCode emits in plain stdout that hint at structured events. OpenCode's
# output format evolves, so all parsing is intentionally isolated here: changing the
# CLI output contract should only require touching this file.
_AUTH_ERROR_MARKERS = (
    "authentication",
    "unauthorized",
    "auth login",
    "401",
    "token expired",
    "not logged in",
)


def parse_line(line: str) -> Optional[StreamEvent]:
    """Convert a single raw OpenCode stdout line into a normalized StreamEvent.

    Returns None for empty lines. Lines that look like JSON event objects are
    decoded; everything else becomes a log (or error) event.
    """
    stripped = line.rstrip("\n")
    if not stripped.strip():
        return None

    # Try structured JSON events first (opencode --print-logs / json modes).
    candidate = stripped.strip()
    if candidate.startswith("{") and candidate.endswith("}"):
        try:
            obj = json.loads(candidate)
            return _from_json_obj(obj, raw=stripped)
        except (json.JSONDecodeError, TypeError):
            pass

    lower = stripped.lower()
    if any(marker in lower for marker in _AUTH_ERROR_MARKERS):
        return StreamEvent(type="error", text=stripped, payload={"kind": "auth"})
    if lower.startswith("error") or " error:" in lower:
        return StreamEvent(type="error", text=stripped)

    return StreamEvent(type="log", text=stripped)


def _from_json_obj(obj: dict, raw: str) -> StreamEvent:
    kind = str(obj.get("type") or obj.get("event") or "log").lower()
    text = str(obj.get("text") or obj.get("message") or obj.get("content") or "")
    mapping = {
        "tool": "tool_call",
        "tool_call": "tool_call",
        "tool_use": "tool_call",
        "edit": "file_edit",
        "file_edit": "file_edit",
        "patch": "file_edit",
        "diff": "diff",
        "message": "assistant_message",
        "assistant": "assistant_message",
        "assistant_message": "assistant_message",
        "error": "error",
        "log": "log",
    }
    event_type = mapping.get(kind, "log")
    return StreamEvent(type=event_type, text=text or raw, payload=obj)


def is_auth_error(event: StreamEvent) -> bool:
    return event.type == "error" and event.payload.get("kind") == "auth"
