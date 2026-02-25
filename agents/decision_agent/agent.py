"""DecisionAgent — Final credit recommendation.

Receives RiskScore + policy rules, applies credit policy,
and generates human-readable recommendation with rationale.
"""

from __future__ import annotations

import logging
from typing import Any

from strands import Agent, tool

from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, registry
from mcp_server.tools.decision_tools import (
    apply_policy as _apply_policy,
    format_recommendation as _format_recommendation,
)
from shared.config import get_settings

logger = logging.getLogger(__name__)

AGENT_ID = "decision_agent"


# ── Strands Tools ──────────────────────────────────────────────────────────

@tool
def apply_credit_policy(
    borrower_id: str,
    overall_risk_score: float = 0.0,
    risk_category: str = "MEDIUM",
    loan_amount: float = 0.0,
    collateral_value: float = 0.0,
    dscr: float = 0.0,
) -> dict:
    """Apply credit policy rules to produce APPROVE/DECLINE/REFER decision.

    Args:
        borrower_id: Borrower identifier
        overall_risk_score: Composite risk score (0-100)
        risk_category: Risk category (LOW/MEDIUM/HIGH)
        loan_amount: Requested loan amount
        collateral_value: Value of pledged collateral
        dscr: Debt Service Coverage Ratio

    Returns:
        Credit decision with rationale and conditions
    """
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_apply_policy(
            borrower_id=borrower_id,
            overall_risk_score=overall_risk_score,
            risk_category=risk_category,
            loan_amount=loan_amount,
            collateral_value=collateral_value,
            dscr=dscr,
        ))
    finally:
        loop.close()


# ── Agent Factory ──────────────────────────────────────────────────────────

def create_decision_agent() -> Agent:
    """Create and configure the DecisionAgent."""
    settings = get_settings()

    system_prompt = (
        "You are the Decision Agent in a credit decisioning pipeline. "
        "Your role is to apply credit policy rules and produce a final "
        "recommendation: APPROVE, DECLINE, or REFER. "
        "Use the apply_credit_policy tool with the risk score and loan details. "
        "Provide clear rationale and any conditions for approval."
    )

    if settings.mock_aws:
        agent = Agent(
            system_prompt=system_prompt,
            tools=[apply_credit_policy],
        )
    else:
        agent = Agent(
            system_prompt=system_prompt,
            model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            tools=[apply_credit_policy],
        )

    return agent


# ── A2A Handler ────────────────────────────────────────────────────────────

async def handle_message(message: A2AMessage) -> A2AMessage:
    """Process an A2A message directed to the DecisionAgent."""
    logger.info("[DecisionAgent] Received task %s from %s", message.task_id, message.from_agent)

    payload = message.payload
    risk_score = payload.get("risk_score", {})
    loan_request = payload.get("loan_request", {})

    try:
        result = await _apply_policy(
            borrower_id=payload.get("borrower_id", "unknown"),
            overall_risk_score=risk_score.get("overall", 0),
            risk_category=risk_score.get("category", "MEDIUM"),
            loan_amount=loan_request.get("loan_amount", 0),
            collateral_value=loan_request.get("collateral_value", 0),
            dscr=payload.get("dscr", 0),
        )
        return message.reply(payload={"credit_decision": result})
    except Exception as e:
        logger.exception("[DecisionAgent] Error applying policy")
        return message.error_reply(str(e))


# ── Registration ───────────────────────────────────────────────────────────

def register():
    """Register the DecisionAgent in the A2A registry."""
    from a2a.router import register_handler

    registry.register(AgentRegistration(
        agent_id=AGENT_ID,
        name="Decision Agent",
        description="Applies credit policy and generates final recommendation",
        capabilities=[
            AgentCapability(
                name="apply_credit_policy",
                description="Apply min score, max LTV, DSCR floor policy rules",
            ),
        ],
    ))
    register_handler(AGENT_ID, handle_message)
    logger.info("DecisionAgent registered")
