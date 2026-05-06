from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class TaskFlags(BaseModel):
    legal: bool = False
    contains_pii: bool = False
    public_sector: bool = False
    external_customer: bool = False
    money_or_contract: bool = False
    urgent: bool = True
    repeated_template: bool = False


class TaskRequest(BaseModel):
    task_title: str = Field(..., min_length=1, max_length=200)
    task_description: str = Field(default="")
    input_text: str = Field(default="")
    business_context: str = Field(default="")
    audience: str = Field(default="internal")  # internal | customer | executive | public
    output_format: str = Field(default="text")
    expected_output_length: Optional[int] = Field(default=None, ge=0)
    realtime_required: bool = Field(default=True)
    flags: TaskFlags = Field(default_factory=TaskFlags)
    user_id: Optional[str] = None
    team_id: Optional[str] = None
    project_id: Optional[str] = None
