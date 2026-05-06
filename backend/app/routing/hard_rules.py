from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from ..schemas.policy import RuleConfig
from ..schemas.routing import Category, RiskScore, RuleVerdict, Tier
from ..schemas.task import TaskRequest


@dataclass
class CompiledRule:
    cfg: RuleConfig
    keyword_patterns: list[re.Pattern[str]]
    flags_required: list[str]
    category_match: str | None

    @classmethod
    def from_config(cls, cfg: RuleConfig) -> "CompiledRule":
        keywords = cfg.when.get("keywords", []) or []
        patterns = [re.compile(re.escape(k), re.IGNORECASE) for k in keywords if k]
        flags = list(cfg.when.get("flags", []) or [])
        cat = cfg.when.get("category")
        return cls(cfg=cfg, keyword_patterns=patterns, flags_required=flags, category_match=cat)

    def matches(self, task: TaskRequest, category: Category) -> bool:
        # category match (optional)
        if self.category_match and self.category_match != category.value:
            return False
        # flags (all required)
        flag_dict = task.flags.model_dump()
        for f in self.flags_required:
            if not flag_dict.get(f):
                return False
        # keywords (any of)
        if self.keyword_patterns:
            haystack = " ".join(
                [
                    task.task_title,
                    task.task_description,
                    task.business_context,
                    task.input_text[:4000],
                ]
            )
            if not any(p.search(haystack) for p in self.keyword_patterns):
                return False
        # If no condition specified, do not match (avoid universal rules)
        if not self.keyword_patterns and not self.flags_required and not self.category_match:
            return False
        return True


def _load_rules(rules_data: list[dict[str, Any]] | list[RuleConfig]) -> list[CompiledRule]:
    out: list[CompiledRule] = []
    for r in rules_data:
        if isinstance(r, RuleConfig):
            cfg = r
        else:
            cfg = RuleConfig(
                id=r.get("id"),
                name=r.get("name", ""),
                when=r.get("when", {}),
                then=r.get("then", {}),
                enabled=r.get("enabled", True),
                priority=r.get("priority", 100),
            )
        if not cfg.enabled:
            continue
        out.append(CompiledRule.from_config(cfg))
    out.sort(key=lambda c: c.cfg.priority)
    return out


def apply_rules(
    task: TaskRequest,
    score: RiskScore,
    category: Category,
    rules: list[dict[str, Any]] | list[RuleConfig],
) -> RuleVerdict:
    compiled = _load_rules(rules)
    verdict = RuleVerdict()
    tier_order = {Tier.cheap: 0, Tier.sonnet: 1, Tier.opus: 2}

    for rule in compiled:
        if not rule.matches(task, category):
            continue
        verdict.triggered.append(rule.cfg.name)
        then = rule.cfg.then
        # forced tier - take strongest
        if "tier" in then:
            try:
                t = Tier(then["tier"])
                if verdict.forced_tier is None or tier_order[t] > tier_order[verdict.forced_tier]:
                    verdict.forced_tier = t
            except ValueError:
                pass
        if then.get("human_review"):
            verdict.require_human_review = True
        if then.get("mask"):
            verdict.mask_pii = True
        if then.get("batch") and not task.realtime_required:
            verdict.force_batch = True
        if then.get("cache"):
            verdict.force_cache = True
    return verdict


def parse_db_rules(rows: list) -> list[RuleConfig]:
    """Convert SQLModel Rule rows -> RuleConfig list."""
    out: list[RuleConfig] = []
    for r in rows:
        try:
            when = json.loads(r.when_json) if isinstance(r.when_json, str) else r.when_json
            then = json.loads(r.then_json) if isinstance(r.then_json, str) else r.then_json
        except Exception:
            when, then = {}, {}
        out.append(
            RuleConfig(
                id=getattr(r, "id", None),
                name=r.name,
                when=when,
                then=then,
                enabled=r.enabled,
                priority=r.priority,
            )
        )
    return out
