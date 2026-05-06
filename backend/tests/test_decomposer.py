from backend.app.routing.decomposer import decompose
from backend.app.schemas.routing import Category, Tier
from backend.app.schemas.task import TaskFlags, TaskRequest


def test_proposal_template_steps(mock_engine):
    task = TaskRequest(
        task_title="RFP analysis",
        task_description="Public RFP",
        input_text="x" * 1000,
        flags=TaskFlags(public_sector=True),
    )
    steps = decompose(task, Category.proposal_analysis, mock_engine)
    assert len(steps) == 6
    names = [s.name for s in steps]
    assert "winning_strategy" in names
    assert "budget_risk_review" in names
    # winning_strategy and budget_risk_review must be opus
    by_name = {s.name: s for s in steps}
    assert by_name["winning_strategy"].model_tier == Tier.opus
    assert by_name["budget_risk_review"].model_tier == Tier.opus


def test_education_template_includes_sensitive_review(mock_engine):
    task = TaskRequest(task_title="lesson", task_description="quiz tutor")
    steps = decompose(task, Category.education, mock_engine)
    names = [s.name for s in steps]
    assert "sensitive_topic_review" in names


def test_unknown_category_uses_engine_fallback(mock_engine):
    task = TaskRequest(
        task_title="something novel",
        task_description="no template will match this category",
    )
    # Pass an empty templates dict to force engine fallback
    steps = decompose(task, Category.transformation, mock_engine, templates={})
    assert len(steps) >= 1
    assert steps[0].name == "single_pass"


def test_template_scales_input_for_first_step(mock_engine):
    task = TaskRequest(
        task_title="long doc",
        task_description="summarize",
        input_text="word " * 5000,
    )
    steps = decompose(task, Category.summarization, mock_engine)
    assert len(steps) >= 1
    # the summarize step has scale_with_input -> est_input_tokens > base
    assert steps[0].est_input_tokens >= 1000
