from __future__ import annotations

from ..schemas.routing import (
    Category,
    ClassResult,
    RiskScore,
    RouteDecision,
    RuleVerdict,
    Tier,
    WorkflowStep,
)


def build_explanation(
    *,
    class_result: ClassResult,
    score: RiskScore,
    verdict: RuleVerdict,
    tier: Tier,
    model_id: str,
    workflow_steps: list[WorkflowStep],
    engine_used: str,
) -> list[str]:
    """Stage-by-stage trace shown on Routing Result page."""
    lines: list[str] = []
    lines.append(
        f"[Engine] '{engine_used}' 엔진을 사용해 분류·스코어링 수행"
    )
    lines.append(
        f"[Classify] 카테고리 = {class_result.category.value} "
        f"(confidence={class_result.confidence:.2f}). {class_result.rationale}"
    )
    lines.append(
        f"[Score] complexity={score.complexity}, ambiguity={score.ambiguity}, "
        f"failure_cost={score.failure_cost}, novelty={score.novelty}, "
        f"quality={score.quality_requirement} → total={score.total}/10"
    )
    if verdict.triggered:
        lines.append(
            f"[Hard Rules] 트리거: {', '.join(verdict.triggered)}"
            + (
                f" → 강제 티어={verdict.forced_tier.value}"
                if verdict.forced_tier
                else ""
            )
            + (" + human review 필요" if verdict.require_human_review else "")
        )
    else:
        lines.append("[Hard Rules] 트리거된 정책 없음")
    if verdict.mask_pii:
        lines.append("[Compliance] 개인정보 포함 가능 → 모델 호출 전 masking 권고")
    if verdict.force_batch:
        lines.append("[Optimization] 비실시간 → Batch API 권고")
    if verdict.force_cache:
        lines.append("[Optimization] 반복 템플릿 → prompt caching 권고")
    lines.append(
        f"[Route] 최종 티어 = {tier.value}, 모델 = {model_id} "
        f"({_tier_explain(tier, score)})"
    )
    if workflow_steps:
        steps_str = " → ".join(
            f"{s.name}({s.model_tier.value})" for s in workflow_steps
        )
        lines.append(f"[Decompose] {len(workflow_steps)} 단계: {steps_str}")
    return lines


def _tier_explain(tier: Tier, score: RiskScore) -> str:
    if tier == Tier.opus:
        return f"high-stakes, total={score.total} → Opus-class"
    if tier == Tier.sonnet:
        return f"normal professional work, total={score.total} → Sonnet-class"
    return f"simple/repetitive, total={score.total} → cheap-tier"


def explain_decision(decision: RouteDecision) -> list[str]:
    return build_explanation(
        class_result=ClassResult(
            category=decision.category,
            confidence=decision.confidence,
            rationale="",
        ),
        score=decision.risk_score,
        verdict=decision.verdict,
        tier=decision.tier,
        model_id=decision.model_id,
        workflow_steps=decision.workflow_steps,
        engine_used=decision.engine_used,
    )


def opus_escalation_reason(decision: RouteDecision) -> str | None:
    """If decision was opus, summarize why for the dashboard."""
    if decision.tier != Tier.opus:
        return None
    if decision.verdict.triggered:
        return f"hard rule: {', '.join(decision.verdict.triggered)}"
    return f"score-based (total={decision.total_score})"


def category_short(category: Category) -> str:
    return category.value
