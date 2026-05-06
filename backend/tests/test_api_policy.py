def test_get_policy_returns_pricing_and_rules(client):
    r = client.get("/policy")
    assert r.status_code == 200
    p = r.json()
    assert "pricing" in p and len(p["pricing"]) > 0
    assert "rules" in p and len(p["rules"]) > 0
    assert "thresholds" in p


def test_pricing_update_reflected_in_subsequent_route(client):
    # raise sonnet input price 10x
    policy = client.get("/policy").json()
    pricing = policy["pricing"]
    # find a sonnet row to bump
    target = next(p for p in pricing if p["tier"] == "sonnet")
    target["input_per_mtok"] = target["input_per_mtok"] * 10
    r = client.put("/policy/pricing", json=[target])
    assert r.status_code == 200

    payload = {
        "task_title": "small sonnet task",
        "task_description": "summarize a short piece",
        "input_text": "lorem ipsum " * 200,
        "business_context": "internal",
        "audience": "customer",
        "output_format": "text",
        "expected_output_length": 200,
        "realtime_required": True,
        "flags": {
            "legal": False, "contains_pii": False, "public_sector": False,
            "external_customer": False, "money_or_contract": False,
            "urgent": True, "repeated_template": False,
        },
    }
    r1 = client.post("/route/preview", json=payload).json()
    cost_after_bump = r1["cost"]["total_cost_usd"]

    # restore
    target["input_per_mtok"] = target["input_per_mtok"] / 10
    client.put("/policy/pricing", json=[target])
    r2 = client.post("/route/preview", json=payload).json()
    cost_after_restore = r2["cost"]["total_cost_usd"]

    assert cost_after_bump > cost_after_restore


def test_thresholds_update(client):
    r = client.put("/policy/thresholds", json={"cheap_max": 2, "sonnet_max": 5})
    assert r.status_code == 200
    p = client.get("/policy").json()
    assert p["thresholds"]["cheap_max"] == 2
    assert p["thresholds"]["sonnet_max"] == 5
    # restore defaults
    client.put("/policy/thresholds", json={"cheap_max": 3, "sonnet_max": 6})
