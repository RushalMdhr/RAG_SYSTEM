"""Health endpoint tests."""

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient, Response


def test_health_endpoint_returns_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    """The health endpoint responds without requiring a live database."""
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://test:test@localhost:5432/test",
    )

    from app.main import app

    async def get_health_response() -> Response:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            return await client.get("/health")

    response = asyncio.run(get_health_response())
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
