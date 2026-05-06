from __future__ import annotations

from ..schemas.cost import Savings
from ..schemas.policy import PricingRow
from ..schemas.routing import Tier, WorkflowStep


def compute_savings(
    steps: list[WorkflowStep],
    pricing: list[PricingRow],
    *,
    baseline_total: float,
    by_tier: dict[str, PricingRow],
) -> Savings:
    """Compute savings if we apply caching, batching, output cap, or downgrade.

    Each saving is computed independently against the baseline. They are not
    mutually exclusive recommendations - the UI shows them as opportunities.
    """
    cache_savings = 0.0
    batch_savings = 0.0
    output_cap_savings = 0.0
    recs: list[str] = []

    for step in steps:
        price = by_tier.get(step.model_tier.value)
        if not price:
            continue
        in_full = step.est_input_tokens * price.input_per_mtok / 1_000_000
        out_full = step.est_output_tokens * price.output_per_mtok / 1_000_000
        # caching: reduce input cost on cacheable steps
        if step.cacheable and price.cache_read_per_mtok > 0:
            in_cached = step.est_input_tokens * price.cache_read_per_mtok / 1_000_000
            cache_savings += max(0.0, in_full - in_cached)
        # batching: discount on batchable steps
        if step.batchable and price.batch_discount > 0:
            batch_savings += (in_full + out_full) * price.batch_discount
        # output cap: if a step has > 800 output tokens, capping at 600 saves ~25%
        if step.est_output_tokens > 800:
            cap_ratio = max(0.0, 1.0 - 600 / step.est_output_tokens)
            output_cap_savings += out_full * cap_ratio

    if cache_savings > 0:
        recs.append("반복 instruction 템플릿에 prompt caching 적용")
    if batch_savings > 0:
        recs.append("비실시간 단계는 Batch API로 비동기 처리")
    if output_cap_savings > 0:
        recs.append("긴 출력 단계는 max_tokens 제한")

    # Downgrade: if any opus step exists, show savings from downgrading to sonnet
    downgrade_savings = 0.0
    sonnet_price = by_tier.get(Tier.sonnet.value)
    opus_price = by_tier.get(Tier.opus.value)
    if sonnet_price and opus_price:
        for step in steps:
            if step.model_tier == Tier.opus:
                opus_cost = (
                    step.est_input_tokens * opus_price.input_per_mtok
                    + step.est_output_tokens * opus_price.output_per_mtok
                ) / 1_000_000
                sonnet_cost = (
                    step.est_input_tokens * sonnet_price.input_per_mtok
                    + step.est_output_tokens * sonnet_price.output_per_mtok
                ) / 1_000_000
                downgrade_savings += max(0.0, opus_cost - sonnet_cost)
    if downgrade_savings > 0:
        recs.append("Opus 단계 중 검증된 일부는 Sonnet으로 downgrade 가능")

    return Savings(
        cache_savings_usd=round(cache_savings, 6),
        batch_savings_usd=round(batch_savings, 6),
        output_cap_savings_usd=round(output_cap_savings, 6),
        downgrade_savings_usd=round(downgrade_savings, 6),
        recommendations=recs,
    )
