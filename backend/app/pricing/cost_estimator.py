from __future__ import annotations

from typing import Iterable

from ..schemas.cost import Alternative, CostBreakdown, Savings, StepCost
from ..schemas.policy import PricingRow
from ..schemas.routing import Tier, WorkflowStep
from .savings import compute_savings


def _pricing_index(pricing: Iterable[PricingRow]) -> dict[str, PricingRow]:
    return {p.model_id: p for p in pricing}


def _by_tier(pricing: Iterable[PricingRow]) -> dict[str, PricingRow]:
    """Pick the first pricing row for each tier (deterministic ordering)."""
    out: dict[str, PricingRow] = {}
    for p in pricing:
        out.setdefault(p.tier, p)
    return out


def _step_cost(
    step: WorkflowStep,
    model_id: str,
    price: PricingRow,
    *,
    apply_cache: bool = False,
    apply_batch: bool = False,
) -> StepCost:
    in_per = price.input_per_mtok
    if apply_cache and step.cacheable and price.cache_read_per_mtok > 0:
        in_per = price.cache_read_per_mtok
    in_cost = step.est_input_tokens * in_per / 1_000_000
    out_cost = step.est_output_tokens * price.output_per_mtok / 1_000_000
    if apply_batch and step.batchable and price.batch_discount > 0:
        in_cost *= 1 - price.batch_discount
        out_cost *= 1 - price.batch_discount
    return StepCost(
        step_name=step.name,
        model_id=model_id,
        tier=step.model_tier.value,
        input_tokens=step.est_input_tokens,
        output_tokens=step.est_output_tokens,
        input_cost_usd=round(in_cost, 6),
        output_cost_usd=round(out_cost, 6),
        total_cost_usd=round(in_cost + out_cost, 6),
    )


def _total_for_tier(
    steps: list[WorkflowStep],
    tier: str,
    by_tier: dict[str, PricingRow],
) -> float:
    price = by_tier.get(tier)
    if not price:
        return 0.0
    total = 0.0
    for step in steps:
        in_cost = step.est_input_tokens * price.input_per_mtok / 1_000_000
        out_cost = step.est_output_tokens * price.output_per_mtok / 1_000_000
        total += in_cost + out_cost
    return round(total, 6)


def estimate(
    steps: list[WorkflowStep],
    pricing: list[PricingRow],
    *,
    apply_cache: bool = False,
    apply_batch: bool = False,
) -> CostBreakdown:
    by_tier = _by_tier(pricing)
    if not by_tier:
        return CostBreakdown(total_cost_usd=0.0)

    per_step: list[StepCost] = []
    total = 0.0
    for step in steps:
        price = by_tier.get(step.model_tier.value)
        if not price:
            continue
        sc = _step_cost(
            step,
            price.model_id,
            price,
            apply_cache=apply_cache,
            apply_batch=apply_batch,
        )
        per_step.append(sc)
        total += sc.total_cost_usd

    total = round(total, 6)

    alternatives: list[Alternative] = []
    for alt_tier in (Tier.cheap.value, Tier.sonnet.value, Tier.opus.value):
        alt_total = _total_for_tier(steps, alt_tier, by_tier)
        alternatives.append(
            Alternative(
                name=f"all_{alt_tier}",
                description=f"모든 단계를 {alt_tier} 티어로 처리",
                total_cost_usd=alt_total,
                delta_vs_recommended_usd=round(alt_total - total, 6),
            )
        )

    savings = compute_savings(steps, pricing, baseline_total=total, by_tier=by_tier)

    return CostBreakdown(
        total_cost_usd=total,
        per_step=per_step,
        alternatives=alternatives,
        savings=savings,
    )


def model_id_for_tier(tier: Tier, pricing: list[PricingRow]) -> str:
    by_tier = _by_tier(pricing)
    p = by_tier.get(tier.value)
    return p.model_id if p else f"unknown-{tier.value}"


def fallback_model_id(tier: Tier, pricing: list[PricingRow]) -> str | None:
    """One tier down from the recommended tier."""
    order = [Tier.cheap, Tier.sonnet, Tier.opus]
    if tier == Tier.cheap:
        return None
    idx = order.index(tier)
    fallback = order[idx - 1]
    return model_id_for_tier(fallback, pricing)
