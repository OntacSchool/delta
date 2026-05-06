from __future__ import annotations

import json
from pathlib import Path

from sqlmodel import select

from ..core.config import get_settings
from ..core.logging import configure_logging, get_logger
from .db import init_db, session_scope
from .models import Pricing, RouteLog, Rule, Sample, Threshold

logger = get_logger(__name__)


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def seed_pricing(force: bool = False) -> None:
    settings = get_settings()
    data = _read_json(settings.data_dir / "pricing.json")
    with session_scope() as s:
        existing = {p.model_id for p in s.exec(select(Pricing)).all()}
        for row in data:
            if row["model_id"] in existing and not force:
                continue
            s.merge(
                Pricing(
                    model_id=row["model_id"],
                    tier=row["tier"],
                    input_per_mtok=float(row["input_per_mtok"]),
                    output_per_mtok=float(row["output_per_mtok"]),
                    cache_read_per_mtok=float(row.get("cache_read_per_mtok", 0)),
                    batch_discount=float(row.get("batch_discount", 0)),
                )
            )


def seed_rules(force: bool = False) -> None:
    settings = get_settings()
    data = _read_json(settings.data_dir / "rules.json")
    with session_scope() as s:
        existing_names = {r.name for r in s.exec(select(Rule)).all()}
        for row in data:
            if row["name"] in existing_names and not force:
                continue
            s.add(
                Rule(
                    name=row["name"],
                    when_json=json.dumps(row.get("when", {})),
                    then_json=json.dumps(row.get("then", {})),
                    enabled=bool(row.get("enabled", True)),
                    priority=int(row.get("priority", 100)),
                )
            )


def seed_thresholds(force: bool = False) -> None:
    with session_scope() as s:
        existing = s.get(Threshold, "tier_cutoffs")
        if existing and not force:
            return
        payload = json.dumps({"cheap_max": 3, "sonnet_max": 6})
        if existing:
            existing.value_json = payload
            s.add(existing)
        else:
            s.add(Threshold(key="tier_cutoffs", value_json=payload))


def seed_samples(force: bool = False) -> None:
    settings = get_settings()
    data = _read_json(settings.data_dir / "samples.json")
    with session_scope() as s:
        existing_ids = {sm.id for sm in s.exec(select(Sample)).all()}
        for row in data:
            if row["id"] in existing_ids and not force:
                continue
            s.merge(
                Sample(
                    id=row["id"],
                    name=row.get("name_ko") or row.get("name_en") or row["id"],
                    payload_json=json.dumps(row, ensure_ascii=False),
                )
            )


def seed_all(force: bool = False) -> None:
    init_db()
    seed_pricing(force=force)
    seed_rules(force=force)
    seed_thresholds(force=force)
    seed_samples(force=force)
    with session_scope() as s:
        n_logs = len(s.exec(select(RouteLog)).all())
        n_pricing = len(s.exec(select(Pricing)).all())
        n_rules = len(s.exec(select(Rule)).all())
        n_samples = len(s.exec(select(Sample)).all())
    logger.info(
        "Seed complete: pricing=%d rules=%d samples=%d logs=%d",
        n_pricing,
        n_rules,
        n_samples,
        n_logs,
    )


if __name__ == "__main__":
    configure_logging()
    seed_all()
