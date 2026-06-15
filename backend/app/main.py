from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import routes_dashboard, routes_document, routes_logs, routes_policy, routes_route, routes_samples
from .core.logging import configure_logging, get_logger
from .storage.seed import seed_all

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[override]
    configure_logging()
    seed_all(force=False)
    logger.info("TokenOps Router backend ready")
    yield


app = FastAPI(
    title="TokenOps Router",
    description="Model routing governance layer for enterprise LLM use",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


app.include_router(routes_route.router)
app.include_router(routes_samples.router)
app.include_router(routes_logs.router)
app.include_router(routes_dashboard.router)
app.include_router(routes_policy.router)
app.include_router(routes_document.router)
