from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class PricingRow(BaseModel):
    model_id: str
    tier: str
    input_per_mtok: float = Field(ge=0)
    output_per_mtok: float = Field(ge=0)
    cache_read_per_mtok: float = Field(default=0.0, ge=0)
    batch_discount: float = Field(default=0.0, ge=0, le=1.0)


class RuleConfig(BaseModel):
    id: Optional[int] = None
    name: str
    when: dict[str, Any] = Field(default_factory=dict)
    then: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    priority: int = 100


class TierThresholds(BaseModel):
    cheap_max: int = 3
    sonnet_max: int = 6
    # opus_max is implicit (anything above sonnet_max up to 10)


class PolicySnapshot(BaseModel):
    pricing: list[PricingRow]
    rules: list[RuleConfig]
    thresholds: TierThresholds
