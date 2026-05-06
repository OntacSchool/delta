from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Tier(str, Enum):
    cheap = "cheap"
    sonnet = "sonnet"
    opus = "opus"


class Category(str, Enum):
    summarization = "summarization"
    extraction = "extraction"
    transformation = "transformation"
    generation = "generation"
    reasoning = "reasoning"
    coding = "coding"
    architecture = "architecture"
    governance = "governance"
    education = "education"
    project_control = "project_control"
    proposal_analysis = "proposal_analysis"


class ClassResult(BaseModel):
    category: Category
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str = ""


class RiskScore(BaseModel):
    complexity: int = Field(ge=0, le=2)
    ambiguity: int = Field(ge=0, le=2)
    failure_cost: int = Field(ge=0, le=2)
    novelty: int = Field(ge=0, le=2)
    quality_requirement: int = Field(ge=0, le=2)

    @property
    def total(self) -> int:
        return (
            self.complexity
            + self.ambiguity
            + self.failure_cost
            + self.novelty
            + self.quality_requirement
        )


class RuleVerdict(BaseModel):
    forced_tier: Optional[Tier] = None
    require_human_review: bool = False
    mask_pii: bool = False
    force_batch: bool = False
    force_cache: bool = False
    triggered: list[str] = Field(default_factory=list)


class WorkflowStep(BaseModel):
    name: str
    model_tier: Tier
    est_input_tokens: int = 0
    est_output_tokens: int = 0
    cacheable: bool = False
    batchable: bool = False
    reason: str = ""


class RouteDecision(BaseModel):
    category: Category
    confidence: float
    risk_score: RiskScore
    total_score: int
    verdict: RuleVerdict
    tier: Tier
    model_id: str
    fallback_model_id: Optional[str] = None
    human_review_required: bool = False
    workflow_steps: list[WorkflowStep] = Field(default_factory=list)
    explanation: list[str] = Field(default_factory=list)
    engine_used: str = "mock"
