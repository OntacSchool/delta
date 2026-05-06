from __future__ import annotations

from ..schemas.routing import Category

CATEGORY_DESCRIPTIONS_KO: dict[Category, str] = {
    Category.summarization: "긴 문서·회의록을 요약",
    Category.extraction: "요구사항·action item·필드 추출",
    Category.transformation: "번역·포맷 변환",
    Category.generation: "초안 작성, 이메일, 콘텐츠 생성",
    Category.reasoning: "사업 판단, 전략 판단",
    Category.coding: "코드 생성·리뷰·리팩토링",
    Category.architecture: "시스템·서비스 설계",
    Category.governance: "법무·보안·감사·규정",
    Category.education: "수업안·퀴즈·tutor prompt",
    Category.project_control: "일정·Jira·blocker 분석",
    Category.proposal_analysis: "RFP 분석, 제안 전략",
}

CATEGORY_DESCRIPTIONS_EN: dict[Category, str] = {
    Category.summarization: "Summarize long documents or meeting notes",
    Category.extraction: "Extract requirements, action items, fields",
    Category.transformation: "Translation, format conversion",
    Category.generation: "Drafting emails, content creation",
    Category.reasoning: "Business judgement, strategic decisions",
    Category.coding: "Code generation, review, refactoring",
    Category.architecture: "System or service design",
    Category.governance: "Legal, security, audit, compliance",
    Category.education: "Lesson plans, quizzes, tutor prompts",
    Category.project_control: "Schedule, Jira, blocker analysis",
    Category.proposal_analysis: "RFP analysis, proposal strategy",
}
