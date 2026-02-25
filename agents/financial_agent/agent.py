"""FinancialAgent — Financial statement analysis and ratio computation.

Receives FinancialData from DocumentAgent via A2A, computes DSCR,
leverage ratio, current ratio, and EBITDA margin.
"""

from __future__ import annotations

import logging
from typing import Any

from strands import Agent, tool

from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, registry
from mcp_server.tools.financial_tools import (
    calculate_ratios as _calculate_ratios,
    get_benchmarks as _get_benchmarks,
)
from shared.config import get_settings

logger = logging.getLogger(__name__)

AGENT_ID = "financial_agent"


# ── Strands Tools ──────────────────────────────────────────────────────────

@tool
def calculate_ratios(
    borrower_id: str,
    revenue: float = 0.0,
    cost_of_goods_sold: float = 0.0,
    operating_expenses: float = 0.0,
    interest_expense: float = 0.0,
    depreciation_amortization: float = 0.0,
    net_income: float = 0.0,
    total_assets: float = 0.0,
    current_assets: float = 0.0,
    total_liabilities: float = 0.0,
    current_liabilities: float = 0.0,
    long_term_debt: float = 0.0,
    operating_cash_flow: float = 0.0,
) -> dict:
    """Calculate financial ratios from raw financial data.

    Args:
        borrower_id: Borrower identifier
        revenue: Total revenue
        cost_of_goods_sold: COGS
        operating_expenses: Total operating expenses
        interest_expense: Interest expense
        depreciation_amortization: D&A
        net_income: Net income
        total_assets: Total assets
        current_assets: Current assets
        total_liabilities: Total liabilities
        current_liabilities: Current liabilities
        long_term_debt: Long-term debt
        operating_cash_flow: Operating cash flow

    Returns:
        Ratio analysis with DSCR, leverage, current ratio, EBITDA margin
    """
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_calculate_ratios(
            borrower_id=borrower_id,
            revenue=revenue,
            cost_of_goods_sold=cost_of_goods_sold,
            operating_expenses=operating_expenses,
            interest_expense=interest_expense,
            depreciation_amortization=depreciation_amortization,
            net_income=net_income,
            total_assets=total_assets,
            current_assets=current_assets,
            total_liabilities=total_liabilities,
            current_liabilities=current_liabilities,
            long_term_debt=long_term_debt,
            operating_cash_flow=operating_cash_flow,
        ))
    finally:
        loop.close()


@tool
def benchmark_against_industry(industry_code: str = "5411") -> dict:
    """Get industry benchmark ratios for comparison.

    Args:
        industry_code: NAICS industry code (e.g., '5411' for Professional Services)

    Returns:
        Industry benchmark ratios for DSCR, leverage, current ratio, EBITDA margin
    """
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_get_benchmarks(industry_code))
    finally:
        loop.close()


# ── Agent Factory ──────────────────────────────────────────────────────────

def create_financial_agent() -> Agent:
    """Create and configure the FinancialAgent."""
    settings = get_settings()

    system_prompt = (
        "You are the Financial Agent in a credit decisioning pipeline. "
        "Your role is to analyze financial data and compute key ratios: "
        "DSCR, leverage ratio, current ratio, and EBITDA margin. "
        "Use the calculate_ratios tool with the financial data provided. "
        "You may also use benchmark_against_industry to compare ratios "
        "against industry standards."
    )

    if settings.mock_aws:
        agent = Agent(
            system_prompt=system_prompt,
            tools=[calculate_ratios, benchmark_against_industry],
        )
    else:
        agent = Agent(
            system_prompt=system_prompt,
            model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            tools=[calculate_ratios, benchmark_against_industry],
        )

    return agent


# ── A2A Handler ────────────────────────────────────────────────────────────

async def handle_message(message: A2AMessage) -> A2AMessage:
    """Process an A2A message directed to the FinancialAgent."""
    logger.info("[FinancialAgent] Received task %s from %s", message.task_id, message.from_agent)

    payload = message.payload
    financial_data = payload.get("financial_data", {})
    borrower_id = payload.get("borrower_id", financial_data.get("borrower_id", "unknown"))

    # Extract financial statement fields
    income = financial_data.get("income_statement", {})
    balance = financial_data.get("balance_sheet", {})
    cashflow = financial_data.get("cash_flow", {})

    try:
        result = await _calculate_ratios(
            borrower_id=borrower_id,
            revenue=income.get("revenue", 0),
            cost_of_goods_sold=income.get("cost_of_goods_sold", 0),
            operating_expenses=income.get("operating_expenses", 0),
            interest_expense=income.get("interest_expense", 0),
            depreciation_amortization=income.get("depreciation_amortization", 0),
            net_income=income.get("net_income", 0),
            total_assets=balance.get("total_assets", 0),
            current_assets=balance.get("current_assets", 0),
            total_liabilities=balance.get("total_liabilities", 0),
            current_liabilities=balance.get("current_liabilities", 0),
            long_term_debt=balance.get("long_term_debt", 0),
            operating_cash_flow=cashflow.get("operating_cash_flow", 0),
        )
        return message.reply(payload={"ratio_analysis": result})
    except Exception as e:
        logger.exception("[FinancialAgent] Error computing ratios")
        return message.error_reply(str(e))


# ── Registration ───────────────────────────────────────────────────────────

def register():
    """Register the FinancialAgent in the A2A registry."""
    from a2a.router import register_handler

    registry.register(AgentRegistration(
        agent_id=AGENT_ID,
        name="Financial Agent",
        description="Computes financial ratios and benchmarks against industry",
        capabilities=[
            AgentCapability(
                name="calculate_ratios",
                description="Compute DSCR, leverage, current ratio, EBITDA margin",
            ),
            AgentCapability(
                name="benchmark_against_industry",
                description="Compare ratios against industry benchmarks",
            ),
        ],
    ))
    register_handler(AGENT_ID, handle_message)
    logger.info("FinancialAgent registered")
