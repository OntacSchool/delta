from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..schemas.policy import PolicySnapshot, PricingRow, RuleConfig, TierThresholds
from ..storage.db import get_session
from ..storage.models import Pricing, Rule
from ..storage.repos import (
    get_threshold,
    list_pricing,
    list_rules,
    set_threshold,
    upsert_pricing,
    upsert_rule,
)


router = APIRouter(prefix="/policy", tags=["policy"])


@router.get("", response_model=PolicySnapshot)
def get_policy(session: Session = Depends(get_session)) -> PolicySnapshot:
    pricing = [
        PricingRow(
            model_id=p.model_id,
            tier=p.tier,
            input_per_mtok=p.input_per_mtok,
            output_per_mtok=p.output_per_mtok,
            cache_read_per_mtok=p.cache_read_per_mtok,
            batch_discount=p.batch_discount,
        )
        for p in list_pricing(session)
    ]
    rules: list[RuleConfig] = []
    for r in list_rules(session, only_enabled=False):
        try:
            when = json.loads(r.when_json) if isinstance(r.when_json, str) else r.when_json
            then = json.loads(r.then_json) if isinstance(r.then_json, str) else r.then_json
        except Exception:
            when, then = {}, {}
        rules.append(
            RuleConfig(
                id=r.id,
                name=r.name,
                when=when or {},
                then=then or {},
                enabled=r.enabled,
                priority=r.priority,
            )
        )
    cutoffs = get_threshold(session, "tier_cutoffs") or {}
    return PolicySnapshot(
        pricing=pricing,
        rules=rules,
        thresholds=TierThresholds(
            cheap_max=int(cutoffs.get("cheap_max", 3)),
            sonnet_max=int(cutoffs.get("sonnet_max", 6)),
        ),
    )


@router.put("/pricing")
def put_pricing(
    rows: list[PricingRow], session: Session = Depends(get_session)
) -> dict:
    if not rows:
        raise HTTPException(status_code=400, detail="empty pricing payload")
    for r in rows:
        upsert_pricing(
            session,
            Pricing(
                model_id=r.model_id,
                tier=r.tier,
                input_per_mtok=r.input_per_mtok,
                output_per_mtok=r.output_per_mtok,
                cache_read_per_mtok=r.cache_read_per_mtok,
                batch_discount=r.batch_discount,
            ),
        )
    return {"updated": len(rows)}


@router.put("/rules")
def put_rules(
    rules: list[RuleConfig], session: Session = Depends(get_session)
) -> dict:
    for r in rules:
        upsert_rule(
            session,
            Rule(
                id=r.id,
                name=r.name,
                when_json=json.dumps(r.when, ensure_ascii=False),
                then_json=json.dumps(r.then, ensure_ascii=False),
                enabled=r.enabled,
                priority=r.priority,
            ),
        )
    return {"updated": len(rules)}


@router.put("/thresholds")
def put_thresholds(
    body: TierThresholds, session: Session = Depends(get_session)
) -> dict:
    set_threshold(session, "tier_cutoffs", body.model_dump())
    return {"updated": True}
