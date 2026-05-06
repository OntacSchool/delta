from backend.app.pricing.cost_estimator import estimate, fallback_model_id, model_id_for_tier
from backend.app.schemas.policy import PricingRow
from backend.app.schemas.routing import Tier, WorkflowStep


PRICING = [
    PricingRow(
        model_id="cheap-1",
        tier="cheap",
        input_per_mtok=1.0,
        output_per_mtok=2.0,
        cache_read_per_mtok=0.1,
        batch_discount=0.5,
    ),
    PricingRow(
        model_id="sonnet-1",
        tier="sonnet",
        input_per_mtok=3.0,
        output_per_mtok=15.0,
        cache_read_per_mtok=0.3,
        batch_discount=0.5,
    ),
    PricingRow(
        model_id="opus-1",
        tier="opus",
        input_per_mtok=5.0,
        output_per_mtok=25.0,
        cache_read_per_mtok=0.5,
        batch_discount=0.5,
    ),
]


def test_known_cost_for_single_step():
    step = WorkflowStep(
        name="x",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=200_000,
    )
    out = estimate([step], PRICING)
    # 1M tokens × $3 = $3 input + 200k × $15 / 1M = $3 output → $6 total
    assert abs(out.total_cost_usd - 6.0) < 1e-6


def test_alternatives_present():
    step = WorkflowStep(name="x", model_tier=Tier.sonnet, est_input_tokens=1000, est_output_tokens=500)
    out = estimate([step], PRICING)
    names = [a.name for a in out.alternatives]
    assert "all_cheap" in names
    assert "all_sonnet" in names
    assert "all_opus" in names


def test_cache_discount_applies_only_to_cacheable():
    step_a = WorkflowStep(
        name="a",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
        cacheable=True,
    )
    step_b = WorkflowStep(
        name="b",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
        cacheable=False,
    )
    no_cache = estimate([step_a, step_b], PRICING)
    with_cache = estimate([step_a, step_b], PRICING, apply_cache=True)
    # Step a goes from 3.0 → 0.3 (cached), step b stays 3.0 → total 6.0 → 3.3
    assert abs(no_cache.total_cost_usd - 6.0) < 1e-6
    assert abs(with_cache.total_cost_usd - 3.3) < 1e-6


def test_model_id_for_tier():
    assert model_id_for_tier(Tier.sonnet, PRICING) == "sonnet-1"


def test_fallback_model_id_one_tier_down():
    assert fallback_model_id(Tier.opus, PRICING) == "sonnet-1"
    assert fallback_model_id(Tier.sonnet, PRICING) == "cheap-1"
    assert fallback_model_id(Tier.cheap, PRICING) is None
