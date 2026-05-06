from __future__ import annotations

import json
from collections import Counter, defaultdict

from fastapi import APIRouter, Depends
from sqlmodel import Session

from ..storage.db import get_session
from ..storage.repos import list_logs


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(
    limit: int = 1000,
    since_days: int | None = None,
    session: Session = Depends(get_session),
) -> dict:
    rows = list_logs(session, limit=limit, since_days=since_days)
    if not rows:
        return {
            "total_estimated_cost_usd": 0.0,
            "log_count": 0,
            "model_mix": [],
            "tier_mix": [],
            "category_mix": [],
            "top_expensive": [],
            "opus_escalation_reasons": [],
            "savings_opportunities_usd": {
                "cache": 0.0,
                "batch": 0.0,
                "output_cap": 0.0,
                "downgrade": 0.0,
            },
        }

    total_cost = 0.0
    tier_counter: Counter = Counter()
    model_counter: Counter = Counter()
    cat_counter: Counter = Counter()
    expensive: list[tuple[float, dict]] = []
    escalations: list[str] = []
    savings_total = defaultdict(float)

    for row in rows:
        cost = json.loads(row.cost_json or "{}")
        c = float(cost.get("total_cost_usd", 0.0))
        total_cost += c
        tier_counter[row.tier] += 1
        model_counter[row.model_id] += 1
        cat_counter[row.category] += 1
        expensive.append(
            (
                c,
                {
                    "id": row.id,
                    "task_title": row.task_title,
                    "category": row.category,
                    "tier": row.tier,
                    "total_cost_usd": c,
                },
            )
        )
        savings = cost.get("savings", {}) or {}
        savings_total["cache"] += savings.get("cache_savings_usd", 0.0)
        savings_total["batch"] += savings.get("batch_savings_usd", 0.0)
        savings_total["output_cap"] += savings.get("output_cap_savings_usd", 0.0)
        savings_total["downgrade"] += savings.get("downgrade_savings_usd", 0.0)
        if row.tier == "opus":
            verdict = json.loads(row.verdict_json or "{}")
            triggered = verdict.get("triggered") or []
            if triggered:
                escalations.append(", ".join(triggered))
            else:
                score = json.loads(row.score_json or "{}")
                total_score = sum(int(score.get(k, 0)) for k in (
                    "complexity", "ambiguity", "failure_cost", "novelty", "quality_requirement"
                ))
                escalations.append(f"score-based (total={total_score})")

    expensive.sort(key=lambda x: x[0], reverse=True)
    top_expensive = [item[1] for item in expensive[:5]]

    return {
        "total_estimated_cost_usd": round(total_cost, 6),
        "log_count": len(rows),
        "model_mix": [{"model_id": m, "count": c} for m, c in model_counter.most_common()],
        "tier_mix": [{"tier": t, "count": c} for t, c in tier_counter.most_common()],
        "category_mix": [{"category": k, "count": v} for k, v in cat_counter.most_common()],
        "top_expensive": top_expensive,
        "opus_escalation_reasons": [
            {"reason": r, "count": c} for r, c in Counter(escalations).most_common()
        ],
        "savings_opportunities_usd": {
            "cache": round(savings_total["cache"], 6),
            "batch": round(savings_total["batch"], 6),
            "output_cap": round(savings_total["output_cap"], 6),
            "downgrade": round(savings_total["downgrade"], 6),
        },
    }
