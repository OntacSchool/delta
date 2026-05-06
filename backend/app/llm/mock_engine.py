"""Deterministic mock engine.

Uses keyword/length heuristics to classify tasks and produce risk scores.
This is the default engine for the pilot demo - no API keys required, and
results are stable across runs so reviewers see the same numbers twice.
"""

from __future__ import annotations

from ..pricing.token_counter import count_tokens
from ..schemas.routing import Category, ClassResult, RiskScore, Tier, WorkflowStep
from ..schemas.task import TaskRequest
from .base import RouterEngine


# Keyword groups (Korean + English) that vote for a category.
_CATEGORY_KEYWORDS: dict[Category, list[str]] = {
    Category.proposal_analysis: [
        "rfp", "제안서", "제안", "사업비", "제안전략", "consortium",
        "수주", "공공", "조달", "사업계획",
    ],
    Category.summarization: [
        "summarize", "요약", "정리", "발췌", "핵심", "한장",
    ],
    Category.extraction: [
        "extract", "추출", "리스트업", "list", "fields", "키 정보",
    ],
    Category.transformation: [
        "translate", "번역", "포맷", "format", "변환", "convert",
    ],
    Category.generation: [
        "draft", "초안", "작성", "이메일", "email", "콘텐츠", "blog",
    ],
    Category.reasoning: [
        "judg", "판단", "결정", "전략", "strategy", "분석", "리스크 판단",
    ],
    Category.coding: [
        "code", "코드", "버그", "bug", "refactor", "리팩토", "implement",
    ],
    Category.architecture: [
        "architecture", "아키텍처", "설계", "design", "system design",
    ],
    Category.governance: [
        "compliance", "규정", "감사", "audit", "법무", "legal", "보안", "security",
    ],
    Category.education: [
        "수업", "lesson", "퀴즈", "quiz", "tutor", "학습", "교과서", "강의",
        "교육", "education",
    ],
    Category.project_control: [
        "jira", "백로그", "backlog", "회의록", "minutes", "일정",
        "blocker", "action item", "스프린트",
    ],
}


def _normalize(text: str) -> str:
    return text.lower()


def _haystack(task: TaskRequest) -> str:
    return _normalize(
        " ".join(
            [
                task.task_title,
                task.task_description,
                task.business_context,
                task.input_text[:2000],
            ]
        )
    )


def _input_tokens(task: TaskRequest) -> int:
    return count_tokens(task.input_text) + count_tokens(task.task_description)


class MockEngine(RouterEngine):
    name = "mock"

    def classify(self, task: TaskRequest) -> ClassResult:
        hay = _haystack(task)
        scores: dict[Category, int] = {c: 0 for c in Category}
        for cat, kws in _CATEGORY_KEYWORDS.items():
            for kw in kws:
                if kw in hay:
                    scores[cat] += 1

        # flag-based boosts
        if task.flags.public_sector or task.flags.money_or_contract:
            scores[Category.proposal_analysis] += 2
        if task.flags.legal:
            scores[Category.governance] += 2

        best, best_score = max(scores.items(), key=lambda kv: kv[1])
        if best_score == 0:
            # Fallback: long input → summarization, short → generation
            best = Category.summarization if _input_tokens(task) > 1500 else Category.generation
            confidence = 0.4
            rationale = "키워드 매칭 없음 — 입력 길이로 추정"
        else:
            total = sum(scores.values()) or 1
            confidence = min(0.95, 0.5 + best_score / max(4, total))
            rationale = f"키워드 hit '{best.value}' = {best_score}회"
        return ClassResult(category=best, confidence=round(confidence, 2), rationale=rationale)

    def score(self, task: TaskRequest, category: Category) -> RiskScore:
        in_toks = _input_tokens(task)
        flags = task.flags

        # complexity: input length + multi-step categories
        complexity = 0
        if in_toks > 800:
            complexity += 1
        if category in {
            Category.proposal_analysis,
            Category.architecture,
            Category.reasoning,
            Category.governance,
        }:
            complexity += 1
        complexity = min(2, complexity)

        # ambiguity: short description but long input = ambiguous; flags ambiguous
        ambiguity = 0
        if in_toks > 0 and len(task.task_description) < 80:
            ambiguity += 1
        if category in {Category.reasoning, Category.governance, Category.proposal_analysis}:
            ambiguity += 1
        ambiguity = min(2, ambiguity)

        # failure cost: legal / money / public sector / external customer
        failure_cost = 0
        if flags.external_customer:
            failure_cost += 1
        if flags.legal or flags.money_or_contract or flags.public_sector:
            failure_cost += 2
        failure_cost = min(2, failure_cost)

        # novelty: repeated_template flag = 0; unusual category = up
        novelty = 1
        if flags.repeated_template:
            novelty = 0
        elif category in {Category.architecture, Category.reasoning}:
            novelty = 2

        # quality requirement: audience executive/public = 2, customer = 1
        if task.audience in {"executive", "public"}:
            quality = 2
        elif task.audience == "customer":
            quality = 1
        else:
            quality = 0
        if category in {Category.governance, Category.architecture}:
            quality = max(quality, 1)

        return RiskScore(
            complexity=complexity,
            ambiguity=ambiguity,
            failure_cost=failure_cost,
            novelty=novelty,
            quality_requirement=quality,
        )

    def decompose(self, task: TaskRequest, category: Category) -> list[WorkflowStep]:
        """Mock decomposer used only when no template matches.

        The real decomposer in routing/decomposer.py prefers data/workflows.json
        templates; this is the engine fallback for unusual tasks.
        """
        in_toks = _input_tokens(task)
        # Single-step default
        return [
            WorkflowStep(
                name="single_pass",
                model_tier=Tier.sonnet,
                est_input_tokens=in_toks or 400,
                est_output_tokens=400,
                cacheable=task.flags.repeated_template,
                batchable=not task.realtime_required,
                reason="기본 single-pass (엔진 분해)",
            )
        ]
