"""DocumentAgent — PDF/document ingestion and financial data extraction.

Uses AWS Textract for PDF extraction in production mode, or mock data
when MOCK_AWS=true.
"""

from __future__ import annotations

import logging
from typing import Any

from strands import Agent, tool

from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, registry
from mcp_server.tools.document_tools import extract_financials as _extract
from shared.config import get_settings

logger = logging.getLogger(__name__)

AGENT_ID = "document_agent"


# ── Strands Tools ──────────────────────────────────────────────────────────

@tool
def extract_financials(document_path: str, borrower_id: str = "unknown") -> dict:
    """Extract structured financial data from a document (PDF or JSON).

    Args:
        document_path: Path or base64 content of financial document
        borrower_id: Unique identifier for the borrower

    Returns:
        Structured financial data with income statement, balance sheet, and cash flows
    """
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_extract(document_path, borrower_id))
    finally:
        loop.close()


# ── Agent Factory ──────────────────────────────────────────────────────────

def create_document_agent() -> Agent:
    """Create and configure the DocumentAgent."""
    settings = get_settings()

    system_prompt = (
        "You are the Document Agent in a credit decisioning pipeline. "
        "Your role is to extract structured financial data from documents. "
        "When given a document path, use the extract_financials tool to "
        "parse and return income statement, balance sheet, and cash flow data. "
        "Always return the data in the structured format expected by downstream agents."
    )

    if settings.mock_aws:
        agent = Agent(
            system_prompt=system_prompt,
            tools=[extract_financials],
        )
    else:
        agent = Agent(
            system_prompt=system_prompt,
            model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            tools=[extract_financials],
        )

    return agent


# ── A2A Handler ────────────────────────────────────────────────────────────

async def handle_message(message: A2AMessage) -> A2AMessage:
    """Process an A2A message directed to the DocumentAgent."""
    logger.info("[DocumentAgent] Received task %s from %s", message.task_id, message.from_agent)

    payload = message.payload
    document_path = payload.get("document_path", "mock_document.pdf")
    borrower_id = payload.get("borrower_id", "unknown")

    try:
        result = await _extract(document_path, borrower_id)
        return message.reply(payload={"financial_data": result})
    except Exception as e:
        logger.exception("[DocumentAgent] Error processing document")
        return message.error_reply(str(e))


# ── Registration ───────────────────────────────────────────────────────────

def register():
    """Register the DocumentAgent in the A2A registry."""
    from a2a.router import register_handler

    registry.register(AgentRegistration(
        agent_id=AGENT_ID,
        name="Document Agent",
        description="Extracts financial data from PDF and structured documents",
        capabilities=[
            AgentCapability(
                name="extract_financials",
                description="Parse financial documents and extract structured data",
            ),
        ],
    ))
    register_handler(AGENT_ID, handle_message)
    logger.info("DocumentAgent registered")
