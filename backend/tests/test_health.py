"""Tests for /health endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    """Create a test client that skips lifespan (no real DB/Redis needed)."""
    # Import here so env is loaded before app initialization
    import os

    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
    os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")

    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_health_endpoint_returns_200(client: AsyncClient):
    """Health endpoint should return 200 even if services are degraded."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "db" in data
    assert "redis" in data
    assert "pgvector" in data


@pytest.mark.anyio
async def test_health_response_structure(client: AsyncClient):
    """Health response must include all expected keys."""
    response = await client.get("/health")
    data = response.json()
    expected_keys = {"status", "db", "redis", "pgvector"}
    assert expected_keys.issubset(data.keys())
