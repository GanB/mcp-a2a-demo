"""MCP tools for risk scoring and credit policy retrieval."""

from __future__ import annotations

import logging
from typing import Any

from shared.config import get_settings
from shared.schemas import RiskBreakdown, RiskCategory, RiskScore

logger = logging.getLogger(__name__)


def _score_credit_history(credit_score: float, years_in_business: int) -> float:
    """Score credit history component (0-100)."""
    # Normalize 300-850 FICO to 0-100
    base = max(0, min(100, (credit_score - 300) / 5.5))
    # Bonus for years in business
    tenure_bonus = min(10, years_in_business)
    return min(100, base + tenure_bonus)


def _score_financial_strength(
    dscr: float,
    current_ratio: float,
    ebitda_margin: float,
) -> float:
    """Score financial strength component (0-100)."""
    dscr_score = min(100, max(0, (dscr - 0.5) / 0.02))
    cr_score = min(100, max(0, (current_ratio - 0.5) / 0.03))
    margin_score = min(100, max(0, ebitda_margin * 400))
    return round((dscr_score * 0.4 + cr_score * 0.3 + margin_score * 0.3), 1)


def _score_collateral(collateral_value: float, loan_amount: float) -> float:
    """Score collateral coverage (0-100)."""
    if loan_amount <= 0:
        return 50.0
    ltv = loan_amount / collateral_value if collateral_value > 0 else 999
    if ltv <= 0.5:
        return 100.0
    elif ltv <= 0.8:
        return 80.0 - (ltv - 0.5) * 100
    elif ltv <= 1.0:
        return 50.0 - (ltv - 0.8) * 150
    else:
        return max(0, 20.0 - (ltv - 1.0) * 20)


def _score_market(industry_code: str) -> float:
    """Score market conditions (0-100). Simplified stub."""
    # Stable industries get higher scores
    stable = {"5411": 75, "5242": 70, "6211": 80}
    return float(stable.get(industry_code, 60))


async def score_risk(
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
) -> dict[str, Any]:
    """Compute weighted composite risk score with breakdown."""
    settings = get_settings()

    credit = _score_credit_history(credit_history_score, years_in_business)
    financial = _score_financial_strength(dscr, current_ratio, ebitda_margin)
    collateral = _score_collateral(collateral_value, loan_amount)
    market = _score_market(industry_code)

    overall = round(
        credit * settings.weight_credit_history
        + financial * settings.weight_financial_strength
        + collateral * settings.weight_collateral
        + market * settings.weight_market,
        1,
    )

    if overall >= 70:
        category = RiskCategory.LOW
    elif overall >= 45:
        category = RiskCategory.MEDIUM
    else:
        category = RiskCategory.HIGH

    result = RiskScore(
        borrower_id=borrower_id,
        overall=overall,
        category=category,
        breakdown=RiskBreakdown(
            credit_history=round(credit, 1),
            financial_strength=round(financial, 1),
            collateral_coverage=round(collateral, 1),
            market_conditions=round(market, 1),
        ),
    )
    return result.model_dump()


async def get_policy_rules() -> dict[str, Any]:
    """Return current credit policy configuration."""
    settings = get_settings()
    return {
        "min_risk_score": settings.min_risk_score,
        "max_ltv": settings.max_ltv,
        "min_dscr": settings.min_dscr,
        "weights": {
            "credit_history": settings.weight_credit_history,
            "financial_strength": settings.weight_financial_strength,
            "collateral": settings.weight_collateral,
            "market": settings.weight_market,
        },
    }


TOOLS = [
    {
        "name": "score_risk",
        "description": "Compute composite risk score across credit history, financials, collateral, and market factors.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "borrower_id": {"type": "string"},
                "dscr": {"type": "number"},
                "leverage_ratio": {"type": "number"},
                "current_ratio": {"type": "number"},
                "ebitda_margin": {"type": "number"},
                "credit_history_score": {"type": "number"},
                "collateral_value": {"type": "number"},
                "loan_amount": {"type": "number"},
                "years_in_business": {"type": "integer"},
                "industry_code": {"type": "string"},
            },
            "required": ["borrower_id"],
        },
    },
    {
        "name": "get_policy_rules",
        "description": "Retrieve current credit policy thresholds and scoring weights.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]
