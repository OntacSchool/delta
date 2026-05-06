from backend.app.routing.scorer import score
from backend.app.schemas.routing import Category
from backend.app.schemas.task import TaskFlags, TaskRequest


def test_score_total_in_range(mock_engine):
    t = TaskRequest(
        task_title="A short task",
        task_description="Just a quick summary",
        audience="internal",
    )
    s = score(t, Category.summarization, mock_engine)
    assert 0 <= s.total <= 10


def test_score_deterministic(mock_engine):
    t = TaskRequest(
        task_title="RFP analysis",
        task_description="Public-sector RFP",
        flags=TaskFlags(public_sector=True),
        audience="executive",
    )
    s1 = score(t, Category.proposal_analysis, mock_engine)
    s2 = score(t, Category.proposal_analysis, mock_engine)
    assert s1 == s2


def test_score_high_for_executive_public(mock_engine):
    t = TaskRequest(
        task_title="RFP",
        task_description="Public sector RFP final submission",
        input_text="x" * 5000,
        flags=TaskFlags(public_sector=True, money_or_contract=True, external_customer=True),
        audience="executive",
    )
    s = score(t, Category.proposal_analysis, mock_engine)
    assert s.total >= 7


def test_score_low_for_repeated_template(mock_engine):
    t = TaskRequest(
        task_title="Standard meeting summary",
        task_description="Quick weekly notes summary",
        flags=TaskFlags(repeated_template=True),
        audience="internal",
    )
    s = score(t, Category.summarization, mock_engine)
    assert s.total <= 3
