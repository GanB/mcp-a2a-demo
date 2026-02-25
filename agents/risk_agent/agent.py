"""RiskAgent — Risk scoring and credit rating.

Receives RatioAnalysis + borrower profile, scores risk across:
credit history, financials, collateral, and market conditions.
"""

from __future__ import annotations

import logging
from typing import Any

from strands import Agent, tool

from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, registry
from mcp_server.tools.risk_tools import score_risk as _score_risk
from shared.config import get_settings

logger = logging.getLogger(__name__)

AGENT_ID = "risk_agent"


# ── Strands Tools ──────────────────────────────────────────────────────────

@tool
def score_risk_factors(
    borrower_id: str,
    dscr: float = 0.0,
    leverage_ratio: float = 0.0,
    current_ratio: float = 0.0,
    ebitda_margin: float = 0.0,
    credit_history_score: float = 700.0,
    collateral_value: float = 0.0,
    loan_amount: float = 0.0,
    years_in_business: int = 5,
    industry_code: str = "5411",
) -> dict:
    """Score risk across credit history, financials, collateral, and market.

    Args:
        borrower_id: Borrower identifier
        dscr: Debt Service Coverage Ratio
        leverage_ratio: Debt-to-equity ratio
        current_ratio: Current assets / current liabilities
        ebitda_margin: EBITDA margin as decimal
        credit_history_score: FICO-like credit score (300-850)
        collateral_value: Value of pledged collateral
        loan_amount: Requested loan amount
        years_in_business: Years the borrower has been operating
        industry_code: NAICS industry code

    Returns:
        Composite risk score (0-100) with category and breakdown
    """
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_score_risk(
            borrower_id=borrower_id,
            dscr=dscr,
            leverage_ratio=leverage_ratio,
            current_ratio=current_ratio,
            ebitda_margin=ebitda_margin,
            credit_history_score=credit_history_score,
            collateral_value=collateral_value,
            loan_amount=loan_amount,
            years_in_business=years_in_business,
            industry_code=industry_code,
        ))
    finally:
        loop.close()


# ── Agent Factory ──────────────────────────────────────────────────────────

def create_risk_agent() -> Agent:
    """Create and configure the RiskAgent."""
    settings = get_settings()

    system_prompt = (
        "You are the Risk Agent in a credit decisioning pipeline. "
        "Your role is to assess risk by scoring the borrower across four dimensions: "
        "credit history, financial strength, collateral coverage, and market conditions. "
        "Use the score_risk_factors tool with the provided ratio analysis and borrower profile. "
        "Return a composite risk score from 0-100 with a risk category (LOW/MEDIUM/HIGH)."
    )

    if settings.mock_aws:
        agent = Agent(
            system_prompt=system_prompt,
            tools=[score_risk_factors],
        )
    else:
        agent = Agent(
            system_prompt=system_prompt,
            model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            tools=[score_risk_factors],
        )

    return agent


# ── A2A Handler ────────────────────────────────────────────────────────────

async def handle_message(message: A2AMessage) -> A2AMessage:
    """Process an A2A message directed to the RiskAgent."""
    logger.info("[RiskAgent] Received task %s from %s", message.task_id, message.from_agent)

    payload = message.payload
    ratio_analysis = payload.get("ratio_analysis", {})
    borrower_profile = payload.get("borrower_profile", {})

    try:
        result = await _score_risk(
            borrower_id=payload.get("borrower_id", "unknown"),
            dscr=ratio_analysis.get("dscr", {}).get("value", 0),
            leverage_ratio=ratio_analysis.get("leverage_ratio", {}).get("value", 0),
            current_ratio=ratio_analysis.get("current_ratio", {}).get("value", 0),
            ebitda_margin=ratio_analysis.get("ebitda_margin", {}).get("value", 0),
            credit_history_score=borrower_profile.get("credit_history_score", 700),
            collateral_value=borrower_profile.get("collateral_value", 0),
            loan_amount=borrower_profile.get("loan_amount", 0),
            years_in_business=borrower_profile.get("years_in_business", 5),
            industry_code=borrower_profile.get("industry_code", "5411"),
        )
        return message.reply(payload={"risk_score": result})
    except Exception as e:
        logger.exception("[RiskAgent] Error scoring risk")
        return message.error_reply(str(e))


# ── Registration ───────────────────────────────────────────────────────────

def register():
    """Register the RiskAgent in the A2A registry."""
    from a2a.router import register_handler

    registry.register(AgentRegistration(
        agent_id=AGENT_ID,
        name="Risk Agent",
        description="Scores risk across credit, financial, collateral, and market dimensions",
        capabilities=[
            AgentCapability(
                name="score_risk_factors",
                description="Compute weighted composite risk score with breakdown",
            ),
        ],
    ))
    register_handler(AGENT_ID, handle_message)
    logger.info("RiskAgent registered")
