from backend.app.routing.classifier import classify
from backend.app.schemas.routing import Category
from backend.app.schemas.task import TaskFlags, TaskRequest


def _task(title: str, description: str = "", flags=None) -> TaskRequest:
    return TaskRequest(
        task_title=title,
        task_description=description,
        flags=flags or TaskFlags(),
    )


def test_classify_rfp(mock_engine):
    t = _task(
        "NIA RFP 분석",
        "RFP 평가기준 해석과 제안 전략",
        TaskFlags(public_sector=True, money_or_contract=True),
    )
    res = classify(t, mock_engine)
    assert res.category == Category.proposal_analysis


def test_classify_meeting_summary(mock_engine):
    t = _task("주간 회의록 요약", "1시간 회의 요약")
    res = classify(t, mock_engine)
    assert res.category == Category.summarization


def test_classify_jira(mock_engine):
    t = _task("Jira 백로그 생성", "PRD에서 Jira backlog 생성")
    res = classify(t, mock_engine)
    assert res.category == Category.project_control


def test_classify_education(mock_engine):
    t = _task("고1 수학 수업 콘텐츠", "교과서에서 퀴즈 quiz tutor 생성")
    res = classify(t, mock_engine)
    assert res.category == Category.education


def test_classify_architecture(mock_engine):
    t = _task("플랫폼 아키텍처 설계", "system architecture design 문서")
    res = classify(t, mock_engine)
    assert res.category == Category.architecture


def test_classify_contract(mock_engine):
    t = _task("계약서 검토", "B사 SaaS 계약 legal compliance 검토", TaskFlags(legal=True))
    res = classify(t, mock_engine)
    assert res.category == Category.governance


def test_classify_fallback_to_generation_for_short(mock_engine):
    t = _task("Hi", "")
    res = classify(t, mock_engine)
    assert res.category in {Category.generation, Category.summarization}
