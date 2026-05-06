import json


def _payload(**overrides):
    base = {
        "task_title": "test routing",
        "task_description": "general task",
        "input_text": "some input content",
        "business_context": "internal",
        "audience": "internal",
        "output_format": "text",
        "expected_output_length": 200,
        "realtime_required": True,
        "flags": {
            "legal": False,
            "contains_pii": False,
            "public_sector": False,
            "external_customer": False,
            "money_or_contract": False,
            "urgent": True,
            "repeated_template": False,
        },
    }
    base.update(overrides)
    return base


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_route_endpoint_returns_decision_and_cost(client):
    r = client.post("/route", json=_payload())
    assert r.status_code == 200, r.text
    body = r.json()
    assert "decision" in body
    assert "cost" in body
    assert body["decision"]["tier"] in {"cheap", "sonnet", "opus"}
    assert body["decision"]["total_score"] >= 0
    assert isinstance(body["decision"]["explanation"], list)


def test_legal_flag_forces_opus_with_review(client):
    r = client.post(
        "/route",
        json=_payload(
            task_title="contract review",
            task_description="legal contract analysis",
            flags={
                "legal": True,
                "contains_pii": False,
                "public_sector": False,
                "external_customer": False,
                "money_or_contract": True,
                "urgent": False,
                "repeated_template": False,
            },
        ),
    )
    assert r.status_code == 200
    d = r.json()["decision"]
    assert d["tier"] == "opus"
    assert d["human_review_required"] is True


def test_route_persists_log(client):
    before = len(client.get("/logs").json())
    r = client.post("/route", json=_payload(task_title="should be logged"))
    assert r.status_code == 200
    after = client.get("/logs").json()
    assert len(after) == before + 1


def test_preview_does_not_persist(client):
    before = len(client.get("/logs").json())
    r = client.post("/route/preview", json=_payload(task_title="not logged"))
    assert r.status_code == 200
    after = client.get("/logs").json()
    assert len(after) == before


def test_samples_endpoint(client):
    r = client.get("/samples")
    assert r.status_code == 200
    rows = r.json()
    ids = {s["id"] for s in rows}
    assert {
        "rfp_analysis",
        "meeting_summary",
        "jira_backlog",
        "ai_education_content",
        "architecture_design",
        "contract_budget_review",
    }.issubset(ids)


def test_dashboard_summary(client):
    # ensure at least one log exists
    client.post("/route", json=_payload(task_title="seed-for-dashboard"))
    r = client.get("/dashboard/summary")
    assert r.status_code == 200
    s = r.json()
    assert s["log_count"] >= 1
    assert "tier_mix" in s and "model_mix" in s
