"""MCP-compliant server exposing agent tools over HTTP+SSE.

Run with: uvicorn mcp_server.server:app --host 0.0.0.0 --port 8001
"""

from __future__ import annotations

import inspect
import json
import logging
import os
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from mcp_server.tools import (
    decision_tools,
    document_tools,
    financial_tools,
    risk_tools,
)

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
)
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Server — Credit Decisioning Tools", version="1.0.0")


# ── Security Headers Middleware ────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Cache-Control"] = "no-store"
        return response


app.add_middleware(SecurityHeadersMiddleware)

# CORS — restricted to known API service origins
_cors_origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://api:8000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
    allow_credentials=False,
)

# ── Tool Registry ──────────────────────────────────────────────────────────

ALL_TOOLS: list[dict[str, Any]] = (
    document_tools.TOOLS
    + financial_tools.TOOLS
    + risk_tools.TOOLS
    + decision_tools.TOOLS
)

# Map tool name -> callable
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

# Build map of tool name -> set of valid parameter names
_TOOL_PARAMS: dict[str, set[str]] = {}
for _name, _handler in TOOL_HANDLERS.items():
    sig = inspect.signature(_handler)
    _TOOL_PARAMS[_name] = set(sig.parameters.keys())


# ── Request / Response Models ──────────────────────────────────────────────

class ToolCallRequest(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResponse(BaseModel):
    tool: str
    result: Any


# ── Argument Validation ────────────────────────────────────────────────────

def _validate_tool_args(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Validate and filter tool arguments against the handler signature."""
    valid_params = _TOOL_PARAMS.get(tool_name, set())
    unknown = set(arguments.keys()) - valid_params
    if unknown:
        raise ValueError(f"Unknown arguments for tool '{tool_name}': {unknown}")
    return {k: v for k, v in arguments.items() if k in valid_params}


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
        validated_args = _validate_tool_args(request.name, request.arguments)
        result = await handler(**validated_args)
        return ToolCallResponse(tool=request.name, result=result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except TypeError as e:
        logger.warning("Invalid arguments for tool %s: %s", request.name, e)
        raise HTTPException(status_code=400, detail="Invalid tool arguments")
    except Exception:
        logger.exception("Tool execution failed: %s", request.name)
        raise HTTPException(status_code=500, detail="Internal tool execution error")


@app.post("/tools/call/stream")
async def call_tool_stream(request: ToolCallRequest):
    """SSE endpoint for streaming tool results."""
    handler = TOOL_HANDLERS.get(request.name)
    if not handler:
        raise HTTPException(status_code=404, detail=f"Tool not found: {request.name}")

    try:
        validated_args = _validate_tool_args(request.name, request.arguments)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    async def event_stream():
        yield f"data: {json.dumps({'event': 'start', 'tool': request.name})}\n\n"
        try:
            result = await handler(**validated_args)
            yield f"data: {json.dumps({'event': 'result', 'data': result}, default=str)}\n\n"
        except Exception:
            logger.exception("Streaming tool execution failed: %s", request.name)
            yield f"data: {json.dumps({'event': 'error', 'error': 'Internal tool execution error'})}\n\n"
        yield f"data: {json.dumps({'event': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
