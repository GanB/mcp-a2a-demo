"""FastAPI application — Credit Decisioning Platform API.

Run with: uvicorn api.main:app --host 0.0.0.0 --port 8000
WARNING: Do not use --reload in production.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from agents.startup import register_all_agents
from api.routers import agents, credit, documents
from api.security import SecurityHeadersMiddleware
from shared.config import get_settings

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Credit Decisioning Platform API",
    version="1.0.0",
    description="Multi-agent credit decisioning with MCP + A2A",
    docs_url="/docs" if settings.mock_aws else None,
    redoc_url="/redoc" if settings.mock_aws else None,
)

# Security headers on every response
app.add_middleware(SecurityHeadersMiddleware)

# CORS — restricted to configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
    allow_credentials=False,
)

# Rate limiting
from api.rate_limit import limiter  # noqa: E402

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Include routers
app.include_router(credit.router)
app.include_router(documents.router)
app.include_router(agents.router)


@app.on_event("startup")
async def startup():
    """Register all agents on application startup."""
    register_all_agents()
    logger.info("API started — all agents registered")


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "api"}
