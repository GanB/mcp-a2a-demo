"""MCP tools for financial ratio computation and benchmarking."""

from __future__ import annotations

import logging
from typing import Any

from shared.schemas import MetricResult, RatioAnalysis, RatioMetric

logger = logging.getLogger(__name__)

# Industry benchmarks by NAICS code prefix
INDUSTRY_BENCHMARKS: dict[str, dict[str, float]] = {
    "5411": {  # Professional services
        "dscr": 1.35,
        "leverage_ratio": 2.5,
        "current_ratio": 1.5,
        "ebitda_margin": 0.18,
    },
    "3361": {  # Manufacturing
        "dscr": 1.50,
        "leverage_ratio": 3.0,
        "current_ratio": 1.8,
        "ebitda_margin": 0.12,
    },
    "default": {
        "dscr": 1.25,
        "leverage_ratio": 3.0,
        "current_ratio": 1.3,
        "ebitda_margin": 0.15,
    },
}


def _classify(value: float, threshold_pass: float, threshold_fail: float, higher_is_better: bool = True) -> MetricResult:
    if higher_is_better:
        if value >= threshold_pass:
            return MetricResult.PASS
        elif value >= threshold_fail:
            return MetricResult.FLAG
        else:
            return MetricResult.FAIL
    else:
        if value <= threshold_pass:
            return MetricResult.PASS
        elif value <= threshold_fail:
            return MetricResult.FLAG
        else:
            return MetricResult.FAIL


async def calculate_ratios(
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
) -> dict[str, Any]:
    """Compute DSCR, leverage ratio, current ratio, and EBITDA margin."""
    logger.info("Calculating ratios for borrower %s", borrower_id)

    ebitda = (revenue - cost_of_goods_sold - operating_expenses
              + depreciation_amortization)

    dscr_val = ebitda / interest_expense if interest_expense > 0 else 99.0
    leverage_val = total_liabilities / (total_assets - total_liabilities) if (total_assets - total_liabilities) > 0 else 99.0
    current_val = current_assets / current_liabilities if current_liabilities > 0 else 99.0
    ebitda_margin_val = ebitda / revenue if revenue > 0 else 0.0

    analysis = RatioAnalysis(
        borrower_id=borrower_id,
        dscr=RatioMetric(
            name="Debt Service Coverage Ratio",
            value=round(dscr_val, 2),
            result=_classify(dscr_val, 1.35, 1.10),
        ),
        leverage_ratio=RatioMetric(
            name="Leverage Ratio (Debt/Equity)",
            value=round(leverage_val, 2),
            result=_classify(leverage_val, 2.5, 4.0, higher_is_better=False),
        ),
        current_ratio=RatioMetric(
            name="Current Ratio",
            value=round(current_val, 2),
            result=_classify(current_val, 1.5, 1.0),
        ),
        ebitda_margin=RatioMetric(
            name="EBITDA Margin",
            value=round(ebitda_margin_val, 4),
            result=_classify(ebitda_margin_val, 0.15, 0.08),
        ),
    )

    # Determine overall health
    results = [
        analysis.dscr.result,
        analysis.leverage_ratio.result,
        analysis.current_ratio.result,
        analysis.ebitda_margin.result,
    ]
    if MetricResult.FAIL in results:
        analysis.overall_financial_health = MetricResult.FAIL
    elif MetricResult.FLAG in results:
        analysis.overall_financial_health = MetricResult.FLAG
    else:
        analysis.overall_financial_health = MetricResult.PASS

    return analysis.model_dump()


async def get_benchmarks(industry_code: str = "5411") -> dict[str, Any]:
    """Return industry benchmark ratios for comparison."""
    benchmarks = INDUSTRY_BENCHMARKS.get(
        industry_code,
        INDUSTRY_BENCHMARKS["default"],
    )
    return {
        "industry_code": industry_code,
        "benchmarks": benchmarks,
    }


TOOLS = [
    {
        "name": "calculate_ratios",
        "description": "Compute financial ratios: DSCR, leverage, current ratio, EBITDA margin from raw financial data.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "borrower_id": {"type": "string", "description": "Borrower identifier"},
                "revenue": {"type": "number"},
                "cost_of_goods_sold": {"type": "number"},
                "operating_expenses": {"type": "number"},
                "interest_expense": {"type": "number"},
                "depreciation_amortization": {"type": "number"},
                "net_income": {"type": "number"},
                "total_assets": {"type": "number"},
                "current_assets": {"type": "number"},
                "total_liabilities": {"type": "number"},
                "current_liabilities": {"type": "number"},
                "long_term_debt": {"type": "number"},
                "operating_cash_flow": {"type": "number"},
            },
            "required": ["borrower_id"],
        },
    },
    {
        "name": "get_benchmarks",
        "description": "Get industry benchmark financial ratios for comparison by NAICS code.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "industry_code": {"type": "string", "description": "NAICS industry code"},
            },
            "required": [],
        },
    },
]
