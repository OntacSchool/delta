from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    router_engine: str = Field(default="mock")
    anthropic_api_key: str = Field(default="")
    openai_api_key: str = Field(default="")

    db_url: str = Field(default=f"sqlite:///{REPO_ROOT}/tokenops.db")

    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    frontend_port: int = Field(default=8501)
    backend_base_url: str = Field(default="http://localhost:8000")

    log_level: str = Field(default="INFO")
    default_lang: str = Field(default="ko")

    data_dir: Path = Field(default=DATA_DIR)

    def effective_engine(self) -> str:
        engine = (self.router_engine or "mock").lower().strip()
        if engine == "anthropic" and not self.anthropic_api_key:
            return "mock"
        if engine == "litellm" and not (self.anthropic_api_key or self.openai_api_key):
            return "mock"
        return engine


@lru_cache
def get_settings() -> Settings:
    return Settings()
