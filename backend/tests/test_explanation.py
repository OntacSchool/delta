from backend.app.routing.explanation import build_explanation, opus_escalation_reason
from backend.app.schemas.routing import (
    Category,
    ClassResult,
    RiskScore,
    RouteDecision,
    RuleVerdict,
    Tier,
    WorkflowStep,
)


def _decision(tier: Tier, triggered: list[str], total: int = 8) -> RouteDecision:
    return RouteDecision(
        category=Category.proposal_analysis,
        confidence=0.9,
        risk_score=RiskScore(
            complexity=2, ambiguity=2, failure_cost=2, novelty=1, quality_requirement=1
        ),
        total_score=total,
        verdict=RuleVerdict(triggered=triggered),
        tier=tier,
        model_id=f"{tier.value}-1",
        workflow_steps=[],
        explanation=[],
        engine_used="mock",
    )


def test_trace_includes_all_stages():
    cls = ClassResult(category=Category.proposal_analysis, confidence=0.9, rationale="kw")
    score = RiskScore(complexity=2, ambiguity=2, failure_cost=2, novelty=1, quality_requirement=1)
    verdict = RuleVerdict(
        triggered=["legal_to_opus"],
        forced_tier=Tier.opus,
        require_human_review=True,
        mask_pii=True,
    )
    steps = [
        WorkflowStep(
            name="strategy",
            model_tier=Tier.opus,
            est_input_tokens=100,
            est_output_tokens=200,
        )
    ]
    lines = build_explanation(
        class_result=cls,
        score=score,
        verdict=verdict,
        tier=Tier.opus,
        model_id="opus-1",
        workflow_steps=steps,
        engine_used="mock",
    )
    joined = "\n".join(lines)
    assert "Engine" in joined
    assert "Classify" in joined
    assert "Score" in joined
    assert "Hard Rules" in joined
    assert "legal_to_opus" in joined
    assert "Route" in joined
    assert "Decompose" in joined
    assert "human review" in joined.lower() or "review" in joined.lower()


def test_opus_reason_for_hard_rule():
    d = _decision(Tier.opus, ["legal_to_opus"])
    assert "legal_to_opus" in (opus_escalation_reason(d) or "")


def test_opus_reason_for_score_only():
    d = _decision(Tier.opus, [], total=9)
    assert "score-based" in (opus_escalation_reason(d) or "")


def test_no_reason_for_non_opus():
    d = _decision(Tier.sonnet, [])
    assert opus_escalation_reason(d) is None
