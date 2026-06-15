from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class StreamEvent(BaseModel):
    """A normalized event flowing from OpenCode through the orchestrator to the UI."""

    type: str  # log|tool_call|file_edit|diff|assistant_message|error|step_start|step_done|plan|run_done
    step_id: Optional[int] = None
    seq: Optional[int] = None
    text: str = ""
    payload: dict = Field(default_factory=dict)
    ts: datetime = Field(default_factory=datetime.utcnow)
