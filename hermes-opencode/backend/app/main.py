from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import routes_auth, routes_goals, routes_memory, routes_run
from .core.config import get_settings
from .core.logging import configure_logging, get_logger
from .storage.db import init_db

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[override]
    configure_logging()
    init_db()
    settings = get_settings()
    logger.info("Hermes-OpenCode backend ready (mode=%s)", settings.effective_mode())
    yield


app = FastAPI(
    title="Hermes-OpenCode",
    description="Hermes-style orchestration over the OpenCode CLI, powered by a Codex subscription",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(routes_auth.router)
app.include_router(routes_goals.router)
app.include_router(routes_run.router)
app.include_router(routes_memory.router)
