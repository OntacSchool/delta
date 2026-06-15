from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

# Force mock mode and an isolated DB/workspace BEFORE app modules import settings.
os.environ["OPENCODE_MODE"] = "mock"


@pytest.fixture(scope="session", autouse=True)
def _env(tmp_path_factory):
    base = tmp_path_factory.mktemp("hermes")
    os.environ["DB_URL"] = f"sqlite:///{base}/test.db"
    os.environ["WORKSPACE_ROOT"] = str(base / "workspaces")
    Path(os.environ["WORKSPACE_ROOT"]).mkdir(parents=True, exist_ok=True)
    # Clear cached settings so the env vars above take effect.
    from backend.app.core.config import get_settings

    get_settings.cache_clear()
    yield


_repo_counter = 0


@pytest.fixture
def git_repo() -> Path:
    """A unique real git repo inside the allowlisted workspace root."""
    global _repo_counter
    _repo_counter += 1
    root = Path(os.environ["WORKSPACE_ROOT"])
    repo = root / f"sample{_repo_counter}"
    repo.mkdir(parents=True, exist_ok=True)
    (repo / "README.md").write_text("# sample\n")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "t@t.t"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=repo, check=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "commit", "--no-gpg-sign", "-qm", "init"],
        cwd=repo,
        check=True,
    )
    return repo


@pytest.fixture(autouse=True)
def _fresh_db():
    from backend.app.storage.db import init_db
    from backend.app.streaming.sse import registry

    init_db()
    registry._runs.clear()
    yield
