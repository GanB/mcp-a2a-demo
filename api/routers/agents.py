"""Agent status and MCP tool proxy endpoints."""

from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter

from a2a.registry import registry
from api.models.requests import AgentStatusResponse
from shared.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["agents"])


@router.get("/agents/status")
async def get_agent_status():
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
async def list_tools():
    """Proxy to MCP server /tools endpoint."""
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.mcp_server_url}/tools")
            return resp.json()
    except Exception:
        # Fallback: return tools directly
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
