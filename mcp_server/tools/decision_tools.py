"""MCP tools for credit policy application and recommendation formatting."""

from __future__ import annotations

import logging
from typing import Any

from shared.config import get_settings
from shared.schemas import CreditDecision, CreditDecisionOutcome

logger = logging.getLogger(__name__)


async def apply_policy(
    borrower_id: str,
    overall_risk_score: float = 0.0,
    risk_category: str = "MEDIUM",
    loan_amount: float = 0.0,
    collateral_value: float = 0.0,
    dscr: float = 0.0,
) -> dict[str, Any]:
    """Apply credit policy rules and produce a decision."""
    settings = get_settings()
    conditions: list[str] = []
    reasons: list[str] = []

    # Check risk score threshold
    score_ok = overall_risk_score >= settings.min_risk_score
    if not score_ok:
        reasons.append(
            f"Risk score {overall_risk_score:.1f} is below minimum threshold "
            f"of {settings.min_risk_score:.1f}"
        )

    # Check LTV
    ltv = loan_amount / collateral_value if collateral_value > 0 else 999.0
    ltv_ok = ltv <= settings.max_ltv
    if not ltv_ok:
        reasons.append(
            f"LTV ratio {ltv:.2f} exceeds maximum of {settings.max_ltv:.2f}"
        )
    elif ltv > settings.max_ltv * 0.9:
        conditions.append("LTV ratio is near policy limit — additional collateral recommended")

    # Check DSCR
    dscr_ok = dscr >= settings.min_dscr
    if not dscr_ok:
        reasons.append(
            f"DSCR {dscr:.2f} is below minimum of {settings.min_dscr:.2f}"
        )

    # Determine decision
    if score_ok and ltv_ok and dscr_ok:
        decision = CreditDecisionOutcome.APPROVE
        rationale = (
            f"All credit policy criteria met. Risk score: {overall_risk_score:.1f}, "
            f"LTV: {ltv:.2f}, DSCR: {dscr:.2f}. Recommendation: APPROVE."
        )
        max_approved = loan_amount
    elif risk_category == "HIGH" or len(reasons) >= 2:
        decision = CreditDecisionOutcome.DECLINE
        rationale = "Credit policy violations: " + "; ".join(reasons)
        max_approved = 0.0
    else:
        decision = CreditDecisionOutcome.REFER
        rationale = (
            "Marginal application requires manual review. Issues: "
            + "; ".join(reasons)
        )
        max_approved = loan_amount * 0.75
        conditions.append("Requires senior credit officer review")

    if decision == CreditDecisionOutcome.APPROVE and risk_category == "MEDIUM":
        conditions.append("Quarterly financial reporting required")

    result = CreditDecision(
        borrower_id=borrower_id,
        decision=decision,
        rationale=rationale,
        conditions=conditions,
        risk_score=overall_risk_score,
        max_approved_amount=max_approved,
    )
    return result.model_dump()


async def format_recommendation(
    borrower_id: str,
    decision: str = "REFER",
    rationale: str = "",
    conditions: list[str] | None = None,
    risk_score: float = 0.0,
) -> dict[str, Any]:
    """Format a human-readable credit recommendation report."""
    conditions = conditions or []

    header = f"CREDIT DECISION REPORT — Borrower {borrower_id}"
    separator = "=" * len(header)

    lines = [
        separator,
        header,
        separator,
        "",
        f"Decision:    {decision}",
        f"Risk Score:  {risk_score:.1f}/100",
        "",
        "Rationale:",
        f"  {rationale}",
        "",
    ]

    if conditions:
        lines.append("Conditions:")
        for i, c in enumerate(conditions, 1):
            lines.append(f"  {i}. {c}")
        lines.append("")

    lines.append(separator)

    return {
        "borrower_id": borrower_id,
        "formatted_report": "\n".join(lines),
        "decision": decision,
    }


TOOLS = [
    {
        "name": "apply_policy",
        "description": "Apply credit policy rules (min score, max LTV, DSCR floor) to produce APPROVE/DECLINE/REFER decision.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "borrower_id": {"type": "string"},
                "overall_risk_score": {"type": "number"},
                "risk_category": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]},
                "loan_amount": {"type": "number"},
                "collateral_value": {"type": "number"},
                "dscr": {"type": "number"},
            },
            "required": ["borrower_id"],
        },
    },
    {
        "name": "format_recommendation",
        "description": "Generate a human-readable credit recommendation report.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "borrower_id": {"type": "string"},
                "decision": {"type": "string"},
                "rationale": {"type": "string"},
                "conditions": {"type": "array", "items": {"type": "string"}},
                "risk_score": {"type": "number"},
            },
            "required": ["borrower_id"],
        },
    },
]
