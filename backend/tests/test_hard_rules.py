from backend.app.routing.hard_rules import apply_rules
from backend.app.schemas.policy import RuleConfig
from backend.app.schemas.routing import Category, RiskScore, Tier
from backend.app.schemas.task import TaskFlags, TaskRequest


_BASE_SCORE = RiskScore(
    complexity=1, ambiguity=1, failure_cost=1, novelty=1, quality_requirement=1
)


def _legal_rule() -> RuleConfig:
    return RuleConfig(
        name="legal_to_opus",
        when={"flags": ["legal"]},
        then={"tier": "opus", "human_review": True},
        priority=10,
    )


def _pii_rule() -> RuleConfig:
    return RuleConfig(
        name="pii_mask",
        when={"flags": ["contains_pii"]},
        then={"mask": True},
        priority=20,
    )


def _cache_rule() -> RuleConfig:
    return RuleConfig(
        name="cache_repeated",
        when={"flags": ["repeated_template"]},
        then={"cache": True},
        priority=80,
    )


def _category_rule() -> RuleConfig:
    return RuleConfig(
        name="gov_to_opus",
        when={"category": "governance"},
        then={"tier": "opus", "human_review": True},
        priority=25,
    )


def test_legal_forces_opus_and_review():
    task = TaskRequest(task_title="x", flags=TaskFlags(legal=True))
    v = apply_rules(task, _BASE_SCORE, Category.summarization, [_legal_rule()])
    assert v.forced_tier == Tier.opus
    assert v.require_human_review is True


def test_pii_forces_mask():
    task = TaskRequest(task_title="x", flags=TaskFlags(contains_pii=True))
    v = apply_rules(task, _BASE_SCORE, Category.summarization, [_pii_rule()])
    assert v.mask_pii is True
    assert v.forced_tier is None


def test_repeated_template_forces_cache():
    task = TaskRequest(
        task_title="x", realtime_required=False, flags=TaskFlags(repeated_template=True)
    )
    v = apply_rules(task, _BASE_SCORE, Category.summarization, [_cache_rule()])
    assert v.force_cache is True


def test_no_rule_no_verdict_fields():
    task = TaskRequest(task_title="x")
    v = apply_rules(task, _BASE_SCORE, Category.summarization, [_legal_rule(), _pii_rule()])
    assert v.forced_tier is None
    assert v.mask_pii is False
    assert v.require_human_review is False


def test_priority_keeps_strongest_tier():
    """If two rules force tiers, the strongest (opus) wins."""
    weaker = RuleConfig(
        name="bump_to_sonnet",
        when={"flags": ["external_customer"]},
        then={"tier": "sonnet"},
        priority=50,
    )
    task = TaskRequest(
        task_title="x", flags=TaskFlags(legal=True, external_customer=True)
    )
    v = apply_rules(
        task, _BASE_SCORE, Category.summarization, [weaker, _legal_rule()]
    )
    assert v.forced_tier == Tier.opus


def test_category_rule_matches():
    task = TaskRequest(task_title="audit review")
    v = apply_rules(task, _BASE_SCORE, Category.governance, [_category_rule()])
    assert v.forced_tier == Tier.opus
    assert "gov_to_opus" in v.triggered
