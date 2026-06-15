from __future__ import annotations

import os
from pathlib import Path

import pytest

from backend.app.workspace import manager
from backend.app.workspace.manager import WorkspaceError


def test_rejects_path_escape():
    with pytest.raises(WorkspaceError):
        manager.resolve_target("../../etc")


def test_rejects_nonexistent():
    with pytest.raises(WorkspaceError):
        manager.resolve_target("does-not-exist-xyz")


def test_rejects_non_git_dir():
    root = Path(os.environ["WORKSPACE_ROOT"])
    plain = root / "plain"
    plain.mkdir(parents=True, exist_ok=True)
    with pytest.raises(WorkspaceError):
        manager.resolve_target(str(plain))


def test_accepts_git_repo_and_captures_diff(git_repo):
    resolved = manager.resolve_target(str(git_repo))
    assert resolved == git_repo.resolve()
    (git_repo / "README.md").write_text("# sample\nchanged\n")
    diff = manager.capture_diff(resolved)
    assert "changed" in diff
