"""MCP-compliant server exposing agent tools over HTTP+SSE.

Run with: uvicorn mcp_server.server:app --host 0.0.0.0 --port 8001
"""

from __future__ import annotations

import json
import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from mcp_server.tools import (
    decision_tools,
    document_tools,
    financial_tools,
    risk_tools,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Server — Credit Decisioning Tools", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Tool Registry ──────────────────────────────────────────────────────────

ALL_TOOLS: list[dict[str, Any]] = (
    document_tools.TOOLS
    + financial_tools.TOOLS
    + risk_tools.TOOLS
    + decision_tools.TOOLS
)

# Map tool name → callable
TOOL_HANDLERS: dict[str, Any] = {
    "extract_financials": document_tools.extract_financials,
    "parse_pdf": document_tools.parse_pdf,
    "calculate_ratios": financial_tools.calculate_ratios,
    "get_benchmarks": financial_tools.get_benchmarks,
    "score_risk": risk_tools.score_risk,
    "get_policy_rules": risk_tools.get_policy_rules,
    "apply_policy": decision_tools.apply_policy,
    "format_recommendation": decision_tools.format_recommendation,
}


# ── Request / Response Models ──────────────────────────────────────────────

class ToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    tool: str
    result: Any


# ── Endpoints ──────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "healthy", "tools_count": len(ALL_TOOLS)}


@app.get("/tools")
async def list_tools():
    """MCP tool discovery endpoint."""
    return {"tools": ALL_TOOLS}


@app.post("/tools/call")
async def call_tool(request: ToolCallRequest):
    """Execute an MCP tool by name."""
    handler = TOOL_HANDLERS.get(request.name)
    if not handler:
        raise HTTPException(status_code=404, detail=f"Tool not found: {request.name}")

    try:
        result = await handler(**request.arguments)
        return ToolCallResponse(tool=request.name, result=result)
    except TypeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid arguments: {e}")
    except Exception as e:
        logger.exception("Tool execution failed: %s", request.name)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/tools/call/stream")
async def call_tool_stream(request: ToolCallRequest):
    """SSE endpoint for streaming tool results."""
    handler = TOOL_HANDLERS.get(request.name)
    if not handler:
        raise HTTPException(status_code=404, detail=f"Tool not found: {request.name}")

    async def event_stream():
        yield f"data: {json.dumps({'event': 'start', 'tool': request.name})}\n\n"
        try:
            result = await handler(**request.arguments)
            yield f"data: {json.dumps({'event': 'result', 'data': result}, default=str)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'event': 'error', 'error': str(e)})}\n\n"
        yield f"data: {json.dumps({'event': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
