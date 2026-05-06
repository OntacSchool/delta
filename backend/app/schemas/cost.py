from __future__ import annotations

from pydantic import BaseModel, Field


class StepCost(BaseModel):
    step_name: str
    model_id: str
    tier: str
    input_tokens: int
    output_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float


class Alternative(BaseModel):
    name: str
    description: str
    total_cost_usd: float
    delta_vs_recommended_usd: float


class Savings(BaseModel):
    cache_savings_usd: float = 0.0
    batch_savings_usd: float = 0.0
    output_cap_savings_usd: float = 0.0
    downgrade_savings_usd: float = 0.0
    recommendations: list[str] = []


class CostBreakdown(BaseModel):
    total_cost_usd: float
    per_step: list[StepCost] = Field(default_factory=list)
    alternatives: list[Alternative] = Field(default_factory=list)
    savings: Savings = Field(default_factory=Savings)
