"""Agent status and MCP tool proxy endpoints."""

from __future__ import annotations

import logging
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends, Request

from a2a.registry import registry
from api.models.requests import AgentStatusResponse
from api.rate_limit import limiter
from api.security import require_api_key
from shared.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["agents"])

# Allowed internal hostnames for MCP proxy (SSRF protection)
_ALLOWED_MCP_HOSTS = {"mcp", "localhost", "127.0.0.1"}


@router.get("/agents/status")
@limiter.limit("60/minute")
async def get_agent_status(
    request: Request,
    api_key: str = Depends(require_api_key),
):
    """Health status of all registered agents."""
    agents = registry.list_agents()
    return [
        AgentStatusResponse(
            agent_id=a.agent_id,
            name=a.name,
            healthy=a.healthy,
            description=a.description,
        )
        for a in agents
    ]


@router.get("/tools")
@limiter.limit("60/minute")
async def list_tools(
    request: Request,
    api_key: str = Depends(require_api_key),
):
    """Proxy to MCP server /tools endpoint."""
    settings = get_settings()

    # SSRF protection: only allow requests to known internal hosts
    parsed = urlparse(settings.mcp_server_url)
    if parsed.hostname not in _ALLOWED_MCP_HOSTS:
        logger.warning("Blocked MCP proxy to untrusted host: %s", parsed.hostname)
        return _fallback_tools()

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.mcp_server_url}/tools")
            resp.raise_for_status()
            return resp.json()
    except Exception:
        logger.warning("MCP server unreachable, returning local tool list")
        return _fallback_tools()


def _fallback_tools() -> dict:
    """Return tools directly when MCP server is unavailable."""
    from mcp_server.tools import (
        decision_tools,
        document_tools,
        financial_tools,
        risk_tools,
    )

    all_tools = (
        document_tools.TOOLS
        + financial_tools.TOOLS
        + risk_tools.TOOLS
        + decision_tools.TOOLS
    )
    return {"tools": all_tools}
