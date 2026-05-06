from __future__ import annotations

from ..schemas.routing import RiskScore, RouteDecision, RuleVerdict, Tier


def tier_from_score(total: int, cheap_max: int = 3, sonnet_max: int = 6) -> Tier:
    if total <= cheap_max:
        return Tier.cheap
    if total <= sonnet_max:
        return Tier.sonnet
    return Tier.opus


def decide(
    score: RiskScore,
    verdict: RuleVerdict,
    *,
    cheap_max: int = 3,
    sonnet_max: int = 6,
) -> tuple[Tier, bool]:
    """Return (tier, human_review_required).

    Forced tier from hard rules takes precedence over total-based tier.
    """
    base_tier = tier_from_score(score.total, cheap_max=cheap_max, sonnet_max=sonnet_max)
    if verdict.forced_tier is not None:
        # Forced tier wins only if it's >= base (escalation, not de-escalation)
        order = {Tier.cheap: 0, Tier.sonnet: 1, Tier.opus: 2}
        tier = (
            verdict.forced_tier
            if order[verdict.forced_tier] >= order[base_tier]
            else base_tier
        )
    else:
        tier = base_tier
    human_review = verdict.require_human_review
    return tier, human_review


def build_decision(
    *,
    category,
    confidence: float,
    score: RiskScore,
    verdict: RuleVerdict,
    tier: Tier,
    model_id: str,
    fallback_model_id: str | None,
    workflow_steps: list,
    explanation: list[str],
    engine_used: str,
) -> RouteDecision:
    return RouteDecision(
        category=category,
        confidence=confidence,
        risk_score=score,
        total_score=score.total,
        verdict=verdict,
        tier=tier,
        model_id=model_id,
        fallback_model_id=fallback_model_id,
        human_review_required=verdict.require_human_review,
        workflow_steps=workflow_steps,
        explanation=explanation,
        engine_used=engine_used,
    )
