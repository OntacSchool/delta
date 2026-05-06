from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..llm.factory import get_engine
from ..pricing.cost_estimator import estimate, fallback_model_id, model_id_for_tier
from ..routing.classifier import classify
from ..routing.decomposer import decompose
from ..routing.explanation import build_explanation
from ..routing.hard_rules import apply_rules, parse_db_rules
from ..routing.router import build_decision, decide
from ..routing.scorer import score as score_task
from ..schemas.policy import PricingRow
from ..schemas.routing import RouteDecision
from ..schemas.task import TaskRequest
from ..storage.db import get_session
from ..storage.models import RouteLog
from ..storage.repos import get_threshold, insert_log, list_pricing, list_rules


router = APIRouter(prefix="/route", tags=["route"])


def _pricing_rows(session: Session) -> list[PricingRow]:
    rows = list_pricing(session)
    return [
        PricingRow(
            model_id=r.model_id,
            tier=r.tier,
            input_per_mtok=r.input_per_mtok,
            output_per_mtok=r.output_per_mtok,
            cache_read_per_mtok=r.cache_read_per_mtok,
            batch_discount=r.batch_discount,
        )
        for r in rows
    ]


def _execute(task: TaskRequest, session: Session, persist: bool) -> tuple[RouteDecision, dict]:
    engine = get_engine()

    # 1. classify
    class_result = classify(task, engine)

    # 2. score
    score = score_task(task, class_result.category, engine)

    # 3. hard rules (DB → RuleConfig)
    rule_rows = list_rules(session, only_enabled=True)
    rules = parse_db_rules(rule_rows)
    verdict = apply_rules(task, score, class_result.category, rules)

    # 4. thresholds
    cutoffs = get_threshold(session, "tier_cutoffs") or {"cheap_max": 3, "sonnet_max": 6}
    cheap_max = int(cutoffs.get("cheap_max", 3))
    sonnet_max = int(cutoffs.get("sonnet_max", 6))

    # 5. tier decision
    tier, _ = decide(score, verdict, cheap_max=cheap_max, sonnet_max=sonnet_max)

    # 6. pricing + model selection
    pricing = _pricing_rows(session)
    if not pricing:
        raise HTTPException(status_code=500, detail="Pricing table empty - run seed")
    model_id = model_id_for_tier(tier, pricing)
    fallback_id = fallback_model_id(tier, pricing)

    # 7. workflow decompose
    steps = decompose(task, class_result.category, engine)
    # Ensure all step tiers have pricing; missing tiers fallback to selected tier
    available_tiers = {p.tier for p in pricing}
    for step in steps:
        if step.model_tier.value not in available_tiers:
            step.model_tier = tier
    # If escalation forced opus, upgrade any opus-needed step left at sonnet for the
    # final-judgement step name pattern
    if verdict.forced_tier and verdict.forced_tier.value == "opus":
        # ensure at least one step is opus
        if not any(s.model_tier.value == "opus" for s in steps):
            if steps:
                steps[-1].model_tier = tier  # tier is opus here

    # 8. cost estimate
    cost = estimate(
        steps,
        pricing,
        apply_cache=verdict.force_cache,
        apply_batch=verdict.force_batch,
    )

    # 9. explanation trace
    explanation = build_explanation(
        class_result=class_result,
        score=score,
        verdict=verdict,
        tier=tier,
        model_id=model_id,
        workflow_steps=steps,
        engine_used=engine.name,
    )

    decision = build_decision(
        category=class_result.category,
        confidence=class_result.confidence,
        score=score,
        verdict=verdict,
        tier=tier,
        model_id=model_id,
        fallback_model_id=fallback_id,
        workflow_steps=steps,
        explanation=explanation,
        engine_used=engine.name,
    )

    if persist:
        log = RouteLog(
            task_title=task.task_title,
            task_text=(task.input_text or "")[:8000],
            category=class_result.category.value,
            score_json=json.dumps(score.model_dump()),
            verdict_json=json.dumps(verdict.model_dump(mode="json")),
            tier=tier.value,
            model_id=model_id,
            steps_json=json.dumps([s.model_dump(mode="json") for s in steps]),
            cost_json=json.dumps(cost.model_dump()),
            explanation_json=json.dumps(explanation, ensure_ascii=False),
            engine_used=engine.name,
        )
        insert_log(session, log)

    return decision, cost.model_dump()


@router.post("")
def route_task(task: TaskRequest, session: Session = Depends(get_session)) -> dict:
    decision, cost = _execute(task, session, persist=True)
    return {"decision": decision.model_dump(mode="json"), "cost": cost}


@router.post("/preview")
def preview_route(task: TaskRequest, session: Session = Depends(get_session)) -> dict:
    decision, cost = _execute(task, session, persist=False)
    return {"decision": decision.model_dump(mode="json"), "cost": cost}
