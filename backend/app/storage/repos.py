from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Optional

from sqlmodel import Session, select

from .models import Pricing, RouteLog, Rule, Sample, Threshold


def list_pricing(session: Session) -> list[Pricing]:
    return list(session.exec(select(Pricing)).all())


def get_pricing(session: Session, model_id: str) -> Optional[Pricing]:
    return session.get(Pricing, model_id)


def upsert_pricing(session: Session, row: Pricing) -> Pricing:
    existing = session.get(Pricing, row.model_id)
    if existing:
        existing.tier = row.tier
        existing.input_per_mtok = row.input_per_mtok
        existing.output_per_mtok = row.output_per_mtok
        existing.cache_read_per_mtok = row.cache_read_per_mtok
        existing.batch_discount = row.batch_discount
        existing.updated_at = datetime.utcnow()
        session.add(existing)
        return existing
    session.add(row)
    return row


def list_rules(session: Session, only_enabled: bool = True) -> list[Rule]:
    stmt = select(Rule).order_by(Rule.priority.asc())
    rows = list(session.exec(stmt).all())
    if only_enabled:
        rows = [r for r in rows if r.enabled]
    return rows


def upsert_rule(session: Session, rule: Rule) -> Rule:
    if rule.id is not None:
        existing = session.get(Rule, rule.id)
        if existing:
            existing.name = rule.name
            existing.when_json = rule.when_json
            existing.then_json = rule.then_json
            existing.enabled = rule.enabled
            existing.priority = rule.priority
            session.add(existing)
            return existing
    session.add(rule)
    return rule


def get_threshold(session: Session, key: str) -> Optional[dict]:
    row = session.get(Threshold, key)
    return json.loads(row.value_json) if row else None


def set_threshold(session: Session, key: str, value: dict) -> None:
    existing = session.get(Threshold, key)
    if existing:
        existing.value_json = json.dumps(value)
        session.add(existing)
    else:
        session.add(Threshold(key=key, value_json=json.dumps(value)))


def list_samples(session: Session) -> list[Sample]:
    return list(session.exec(select(Sample)).all())


def get_sample(session: Session, sample_id: str) -> Optional[Sample]:
    return session.get(Sample, sample_id)


def insert_log(session: Session, log: RouteLog) -> RouteLog:
    session.add(log)
    session.flush()
    return log


def list_logs(
    session: Session,
    *,
    limit: int = 100,
    category: Optional[str] = None,
    tier: Optional[str] = None,
    since_days: Optional[int] = None,
) -> list[RouteLog]:
    stmt = select(RouteLog).order_by(RouteLog.created_at.desc())
    if category:
        stmt = stmt.where(RouteLog.category == category)
    if tier:
        stmt = stmt.where(RouteLog.tier == tier)
    if since_days:
        cutoff = datetime.utcnow() - timedelta(days=since_days)
        stmt = stmt.where(RouteLog.created_at >= cutoff)
    stmt = stmt.limit(limit)
    return list(session.exec(stmt).all())


def get_log(session: Session, log_id: int) -> Optional[RouteLog]:
    return session.get(RouteLog, log_id)
