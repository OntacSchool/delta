from backend.app.routing.router import decide, tier_from_score
from backend.app.schemas.routing import RiskScore, RuleVerdict, Tier


def _score(total: int) -> RiskScore:
    # distribute total across dims
    dims = [0, 0, 0, 0, 0]
    i = 0
    rem = total
    while rem > 0:
        if dims[i] < 2:
            dims[i] += 1
            rem -= 1
        i = (i + 1) % 5
    return RiskScore(
        complexity=dims[0],
        ambiguity=dims[1],
        failure_cost=dims[2],
        novelty=dims[3],
        quality_requirement=dims[4],
    )


def test_tier_from_score_cheap():
    assert tier_from_score(0) == Tier.cheap
    assert tier_from_score(3) == Tier.cheap


def test_tier_from_score_sonnet():
    assert tier_from_score(4) == Tier.sonnet
    assert tier_from_score(6) == Tier.sonnet


def test_tier_from_score_opus():
    assert tier_from_score(7) == Tier.opus
    assert tier_from_score(10) == Tier.opus


def test_decide_uses_total_when_no_verdict():
    s = _score(5)
    tier, hr = decide(s, RuleVerdict())
    assert tier == Tier.sonnet
    assert hr is False


def test_decide_forced_tier_escalates():
    s = _score(2)
    v = RuleVerdict(forced_tier=Tier.opus, require_human_review=True)
    tier, hr = decide(s, v)
    assert tier == Tier.opus
    assert hr is True


def test_decide_forced_tier_does_not_de_escalate():
    s = _score(9)
    v = RuleVerdict(forced_tier=Tier.cheap)
    tier, _ = decide(s, v)
    # forced cheap on a 9-point task should not downgrade
    assert tier == Tier.opus
