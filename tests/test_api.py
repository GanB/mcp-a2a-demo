"""Tests for the FastAPI backend.

API_SECRET_KEY is unset in test env (via conftest.py MOCK_AWS=true),
so auth is disabled (dev/demo mode) and no X-API-Key header is needed.

When API_SECRET_KEY is set, all protected endpoints require the header.
"""

import os
import pytest
from httpx import AsyncClient, ASGITransport
from api.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_health_has_security_headers():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


@pytest.mark.asyncio
async def test_agents_status():
    # Ensure agents are registered (startup event doesn't fire in test transport)
    from agents.startup import register_all_agents
    from a2a.registry import registry
    if not registry.list_agents():
        register_all_agents()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/agents/status")
    assert resp.status_code == 200
    agents = resp.json()
    assert isinstance(agents, list)
    assert len(agents) == 5  # all 5 agents registered


@pytest.mark.asyncio
async def test_list_tools():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/tools")
    assert resp.status_code == 200
    data = resp.json()
    assert "tools" in data
    assert len(data["tools"]) == 8  # 8 total MCP tools


@pytest.mark.asyncio
async def test_submit_evaluation():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/v1/credit/evaluate", json={
            "borrower_name": "Test Corp",
            "loan_amount": 500000,
            "loan_purpose": "Working capital",
            "collateral_value": 750000,
            "industry_code": "5411",
        })
    assert resp.status_code == 200
    data = resp.json()
    assert "task_id" in data
    assert data["status"] == "PENDING"
    # Full UUID (36 chars) instead of truncated 12-char
    assert len(data["task_id"]) == 36


@pytest.mark.asyncio
async def test_get_nonexistent_task():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/v1/credit/nonexistent-task")
    assert resp.status_code == 404
    # Error message should NOT leak the task_id back
    assert "nonexistent-task" not in resp.json().get("detail", "")


@pytest.mark.asyncio
async def test_auth_enforced_when_key_configured():
    """When API_SECRET_KEY is set, requests without the header are rejected."""
    os.environ["API_SECRET_KEY"] = "test-secret-key-12345"
    # Must clear cached settings so new env var is picked up
    from shared.config import get_settings
    get_settings.cache_clear()

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Without header -> 401
            resp = await client.get("/api/v1/agents/status")
            assert resp.status_code == 401

            # With wrong key -> 403
            resp = await client.get(
                "/api/v1/agents/status",
                headers={"X-API-Key": "wrong-key"},
            )
            assert resp.status_code == 403

            # With correct key -> 200
            resp = await client.get(
                "/api/v1/agents/status",
                headers={"X-API-Key": "test-secret-key-12345"},
            )
            assert resp.status_code == 200
    finally:
        os.environ.pop("API_SECRET_KEY", None)
        get_settings.cache_clear()
