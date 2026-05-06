from backend.app.pricing.savings import compute_savings
from backend.app.schemas.policy import PricingRow
from backend.app.schemas.routing import Tier, WorkflowStep


def _by_tier(rows):
    return {r.tier: r for r in rows}


PRICING = [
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


def test_cache_only_on_cacheable():
    step = WorkflowStep(
        name="a",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
        cacheable=True,
    )
    s = compute_savings([step], PRICING, baseline_total=3.0, by_tier=_by_tier(PRICING))
    # 3.0 - 0.3 = 2.7
    assert abs(s.cache_savings_usd - 2.7) < 1e-6


def test_no_cache_savings_when_not_cacheable():
    step = WorkflowStep(
        name="a",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
        cacheable=False,
    )
    s = compute_savings([step], PRICING, baseline_total=3.0, by_tier=_by_tier(PRICING))
    assert s.cache_savings_usd == 0.0


def test_batch_savings_only_on_batchable():
    step = WorkflowStep(
        name="a",
        model_tier=Tier.sonnet,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
        batchable=True,
    )
    s = compute_savings([step], PRICING, baseline_total=3.0, by_tier=_by_tier(PRICING))
    # 50% of 3.0 = 1.5
    assert abs(s.batch_savings_usd - 1.5) < 1e-6


def test_output_cap_for_long_outputs():
    step = WorkflowStep(
        name="a",
        model_tier=Tier.sonnet,
        est_input_tokens=0,
        est_output_tokens=2000,
    )
    s = compute_savings([step], PRICING, baseline_total=0.03, by_tier=_by_tier(PRICING))
    # output cost = 2000 × 15 / 1M = 0.03; cap_ratio = 1 - 600/2000 = 0.7
    # savings ≈ 0.03 × 0.7 = 0.021
    assert abs(s.output_cap_savings_usd - 0.021) < 1e-6


def test_downgrade_savings_when_opus_step():
    step = WorkflowStep(
        name="judgement",
        model_tier=Tier.opus,
        est_input_tokens=1_000_000,
        est_output_tokens=0,
    )
    s = compute_savings([step], PRICING, baseline_total=5.0, by_tier=_by_tier(PRICING))
    # opus input 5.0, sonnet input 3.0 → savings 2.0
    assert abs(s.downgrade_savings_usd - 2.0) < 1e-6
