from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # OpenCode integration. mode: "real" runs the opencode CLI, "mock" uses the
    # scripted client (no Codex subscription needed). "auto" picks real when the
    # binary is present, otherwise mock.
    opencode_mode: str = Field(default="auto")
    opencode_bin: str = Field(default="opencode")
    opencode_model: str = Field(default="codex/gpt-5.2-codex")

    db_url: str = Field(default=f"sqlite:///{PROJECT_ROOT}/hermes.db")

    # Allowlisted base directory that target repos must live inside.
    workspace_root: Path = Field(default=PROJECT_ROOT / "workspaces")

    max_concurrent_runs: int = Field(default=2)
    step_timeout_sec: int = Field(default=900)
    planner_max_steps: int = Field(default=8)
    require_git_repo: bool = Field(default=True)

    backend_host: str = Field(default="127.0.0.1")
    backend_port: int = Field(default=8000)
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://127.0.0.1:5173"])

    log_level: str = Field(default="INFO")

    def effective_mode(self) -> str:
        """Resolve the configured mode to a concrete 'real' or 'mock'."""
        mode = (self.opencode_mode or "auto").lower().strip()
        if mode == "mock":
            return "mock"
        if mode == "real":
            return "real"
        # auto: prefer real when the opencode binary is discoverable.
        import shutil

        return "real" if shutil.which(self.opencode_bin) else "mock"


@lru_cache
def get_settings() -> Settings:
    return Settings()
