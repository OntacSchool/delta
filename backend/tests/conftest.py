from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator

import pytest

# Force mock engine and isolated SQLite per test session before app imports
_TMPDB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMPDB.close()
os.environ["ROUTER_ENGINE"] = "mock"
os.environ["DB_URL"] = f"sqlite:///{_TMPDB.name}"

# Now import after env is set
from backend.app.core.config import get_settings  # noqa: E402
from backend.app.llm.factory import _get_engine_cached, get_engine  # noqa: E402
from backend.app.llm.mock_engine import MockEngine  # noqa: E402
from backend.app.storage.db import init_db  # noqa: E402
from backend.app.storage.seed import seed_all  # noqa: E402

# Reload settings cache so DB_URL takes effect
get_settings.cache_clear()  # type: ignore[attr-defined]


@pytest.fixture(scope="session", autouse=True)
def _seed_session() -> Iterator[None]:
    init_db()
    seed_all(force=True)
    yield


@pytest.fixture
def mock_engine() -> MockEngine:
    _get_engine_cached.cache_clear()  # type: ignore[attr-defined]
    return MockEngine()


@pytest.fixture
def engine() -> MockEngine:
    return get_engine("mock")  # type: ignore[return-value]


@pytest.fixture
def session() -> Iterator:
    from backend.app.storage.db import session_scope

    with session_scope() as s:
        yield s


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from backend.app.main import app

    with TestClient(app) as c:
        yield c
