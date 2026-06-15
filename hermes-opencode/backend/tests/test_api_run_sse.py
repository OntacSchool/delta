from __future__ import annotations


from fastapi.testclient import TestClient

from backend.app.main import app


def _read_events(client, run_id, limit=200):
    events = []
    with client.stream("GET", f"/runs/{run_id}/stream") as resp:
        assert resp.status_code == 200
        for line in resp.iter_lines():
            if not line:
                continue
            if line.startswith("event:"):
                events.append(line.split(":", 1)[1].strip())
            if "end" in events or len(events) > limit:
                break
    return events


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_auth_status_mock_mode():
    with TestClient(app) as client:
        data = client.get("/auth/status").json()
        assert data["mode"] == "mock"
        assert data["available"] is True


def test_end_to_end_run_streams_plan_to_done(git_repo):
    with TestClient(app) as client:
        created = client.post(
            "/goals",
            json={"goal": "add a feature", "target_dir": str(git_repo)},
        )
        assert created.status_code == 200
        goal_id = created.json()["id"]

        started = client.post(f"/goals/{goal_id}/run")
        assert started.status_code == 200
        run_id = started.json()["run_id"]

        events = _read_events(client, run_id)
        assert "plan" in events
        assert "step_start" in events
        assert "run_done" in events or "end" in events

        detail = client.get(f"/goals/{goal_id}").json()
        assert detail["plan"] is not None
        assert len(detail["plan"]["steps"]) == 3


def test_memory_endpoint_after_run(git_repo):
    with TestClient(app) as client:
        goal_id = client.post(
            "/goals", json={"goal": "g", "target_dir": str(git_repo)}
        ).json()["id"]
        run_id = client.post(f"/goals/{goal_id}/run").json()["run_id"]
        _read_events(client, run_id)
        mem = client.get("/memory").json()
        assert any(m["target_dir"] == str(git_repo) for m in mem)
