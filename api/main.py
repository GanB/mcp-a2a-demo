"""FastAPI application — Credit Decisioning Platform API.

Run with: uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agents.startup import register_all_agents
from api.routers import agents, credit, documents

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Credit Decisioning Platform API",
    version="1.0.0",
    description="Multi-agent credit decisioning with MCP + A2A",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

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
