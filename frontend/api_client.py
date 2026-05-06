from __future__ import annotations

import os
from typing import Any

import httpx

DEFAULT_BASE = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
TIMEOUT = httpx.Timeout(30.0)


def _client() -> httpx.Client:
    return httpx.Client(base_url=DEFAULT_BASE, timeout=TIMEOUT)


def list_samples() -> list[dict[str, Any]]:
    with _client() as c:
        r = c.get("/samples")
        r.raise_for_status()
        return r.json()


def get_sample(sample_id: str) -> dict[str, Any]:
    with _client() as c:
        r = c.get(f"/samples/{sample_id}")
        r.raise_for_status()
        return r.json()


def route_task(payload: dict[str, Any], persist: bool = True) -> dict[str, Any]:
    path = "/route" if persist else "/route/preview"
    with _client() as c:
        r = c.post(path, json=payload)
        r.raise_for_status()
        return r.json()


def list_logs(
    *,
    category: str | None = None,
    tier: str | None = None,
    since_days: int | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    params: dict[str, Any] = {"limit": limit}
    if category:
        params["category"] = category
    if tier:
        params["tier"] = tier
    if since_days is not None:
        params["since_days"] = since_days
    with _client() as c:
        r = c.get("/logs", params=params)
        r.raise_for_status()
        return r.json()


def get_log(log_id: int) -> dict[str, Any]:
    with _client() as c:
        r = c.get(f"/logs/{log_id}")
        r.raise_for_status()
        return r.json()


def get_dashboard(since_days: int | None = None) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if since_days is not None:
        params["since_days"] = since_days
    with _client() as c:
        r = c.get("/dashboard/summary", params=params)
        r.raise_for_status()
        return r.json()


def get_policy() -> dict[str, Any]:
    with _client() as c:
        r = c.get("/policy")
        r.raise_for_status()
        return r.json()


def put_pricing(rows: list[dict[str, Any]]) -> dict[str, Any]:
    with _client() as c:
        r = c.put("/policy/pricing", json=rows)
        r.raise_for_status()
        return r.json()


def put_rules(rules: list[dict[str, Any]]) -> dict[str, Any]:
    with _client() as c:
        r = c.put("/policy/rules", json=rules)
        r.raise_for_status()
        return r.json()


def put_thresholds(body: dict[str, Any]) -> dict[str, Any]:
    with _client() as c:
        r = c.put("/policy/thresholds", json=body)
        r.raise_for_status()
        return r.json()
