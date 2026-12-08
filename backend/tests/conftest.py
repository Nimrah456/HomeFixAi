"""Shared pytest fixtures for FieldPulse AI backend tests."""

import asyncio
import os
from pathlib import Path
import sys
import tempfile

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Isolate test DB before any app.* modules import app.db.database
_TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="fieldpulse_pytest_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TEST_TMP_DIR / 'test_fieldpulse.db').as_posix()}"
os.environ["EVAL_RESULTS_DIR"] = str(_TEST_TMP_DIR / "eval_results")
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"


class SyncASGIClient:
    """Thread-free synchronous wrapper over httpx.AsyncClient + ASGITransport."""

    def __init__(self, app):
        self._app = app
        self._runner = asyncio.Runner()
        self._cm = None
        self._http = None

    def __enter__(self):
        async def _startup():
            self._cm = self._app.router.lifespan_context(self._app)
            await self._cm.__aenter__()
            self._http = httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self._app),
                base_url="http://testserver",
            )
            await self._http.__aenter__()

        self._runner.run(_startup())
        return self

    def __exit__(self, exc_type, exc, tb):
        async def _shutdown():
            if self._http is not None:
                await self._http.__aexit__(exc_type, exc, tb)
            if self._cm is not None:
                await self._cm.__aexit__(exc_type, exc, tb)

        try:
            self._runner.run(_shutdown())
        finally:
            self._runner.close()

    def request(self, method: str, url: str, **kwargs):
        return self._runner.run(self._http.request(method, url, **kwargs))

    def get(self, url: str, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs):
        return self.request("POST", url, **kwargs)

    def patch(self, url: str, **kwargs):
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs):
        return self.request("DELETE", url, **kwargs)


@pytest.fixture(scope="session")
def client():
    """Creates an isolated FastAPI client backed by a fresh temporary SQLite database."""
    from app.core.config import get_settings
    from app.db import database

    get_settings.cache_clear()
    database.engine = database.build_engine(os.environ["DATABASE_URL"])
    database.SessionLocal.configure(bind=database.engine)

    from app.main import create_app

    app = create_app()
    with SyncASGIClient(app) as test_client:
        yield test_client
