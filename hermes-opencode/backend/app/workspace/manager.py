"""Workspace safety boundary.

An autonomous coding agent can edit arbitrary files, so every target directory is
validated against an allowlisted root and (by default) must be a git repo so edits
are recoverable. Git snapshots let us capture a per-step diff for the UI.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from ..core.config import get_settings


class WorkspaceError(ValueError):
    """Raised when a target directory is rejected."""


def resolve_target(target_dir: str) -> Path:
    """Resolve and validate a target directory inside the allowlisted root."""
    settings = get_settings()
    root = settings.workspace_root.resolve()
    root.mkdir(parents=True, exist_ok=True)

    candidate = Path(target_dir).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()

    if root not in resolved.parents and resolved != root:
        raise WorkspaceError(
            f"target_dir must be inside workspace_root ({root}); got {resolved}"
        )
    if not resolved.exists():
        raise WorkspaceError(f"target_dir does not exist: {resolved}")
    if not resolved.is_dir():
        raise WorkspaceError(f"target_dir is not a directory: {resolved}")

    if settings.require_git_repo and not _is_git_repo(resolved):
        raise WorkspaceError(
            f"target_dir is not a git repo: {resolved}. "
            "Required so agent edits are recoverable (disable with REQUIRE_GIT_REPO=false)."
        )
    return resolved


def _is_git_repo(path: Path) -> bool:
    return _git(path, ["rev-parse", "--is-inside-work-tree"]).strip() == "true"


def head_commit(path: Path) -> str:
    return _git(path, ["rev-parse", "HEAD"]).strip()


def capture_diff(path: Path) -> str:
    """Return the working-tree diff including untracked files (best-effort)."""
    if not _is_git_repo(path):
        return ""
    tracked = _git(path, ["diff"])
    untracked = _git(path, ["ls-files", "--others", "--exclude-standard"]).strip()
    extras = []
    for rel in untracked.splitlines():
        rel = rel.strip()
        if rel:
            extras.append(_git(path, ["diff", "--no-index", "/dev/null", rel], allow_fail=True))
    return tracked + ("\n".join(extras) if extras else "")


def _git(path: Path, args: list[str], allow_fail: bool = False) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=str(path),
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""
    if result.returncode != 0 and not allow_fail:
        return result.stdout
    return result.stdout
