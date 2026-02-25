"""Tests for MCP tool implementations."""

import pytest
from mcp_server.tools.document_tools import extract_financials, parse_pdf
from mcp_server.tools.financial_tools import calculate_ratios, get_benchmarks
from mcp_server.tools.risk_tools import score_risk, get_policy_rules
from mcp_server.tools.decision_tools import apply_policy, format_recommendation


@pytest.mark.asyncio
async def test_extract_financials():
    result = await extract_financials("mock.pdf", "test-001")
    assert result["borrower_id"] == "test-001"
    assert result["income_statement"]["revenue"] == 5_000_000
    assert result["balance_sheet"]["total_assets"] == 8_000_000
    assert result["source"] == "mock"


@pytest.mark.asyncio
async def test_parse_pdf():
    result = await parse_pdf("base64content")
    assert result["pages"] == 3
    assert result["confidence"] > 0


@pytest.mark.asyncio
async def test_calculate_ratios():
    result = await calculate_ratios(
        borrower_id="test-001",
        revenue=5_000_000,
        cost_of_goods_sold=2_800_000,
        operating_expenses=1_200_000,
        interest_expense=150_000,
        depreciation_amortization=200_000,
        net_income=680_000,
        total_assets=8_000_000,
        current_assets=3_200_000,
        total_liabilities=4_500_000,
        current_liabilities=1_800_000,
        long_term_debt=2_200_000,
        operating_cash_flow=900_000,
    )
    assert result["borrower_id"] == "test-001"
    assert result["dscr"]["value"] > 0
    assert result["leverage_ratio"]["value"] > 0
    assert result["current_ratio"]["value"] > 0
    assert result["ebitda_margin"]["value"] > 0


@pytest.mark.asyncio
async def test_calculate_ratios_zero_division():
    result = await calculate_ratios(
        borrower_id="test-002",
        interest_expense=0,  # should not cause division by zero
        current_liabilities=0,
        revenue=0,
    )
    assert result["dscr"]["value"] == 99.0  # fallback
    assert result["ebitda_margin"]["value"] == 0.0


@pytest.mark.asyncio
async def test_get_benchmarks():
    result = await get_benchmarks("5411")
    assert result["industry_code"] == "5411"
    assert "dscr" in result["benchmarks"]


@pytest.mark.asyncio
async def test_get_benchmarks_default():
    result = await get_benchmarks("9999")
    assert result["benchmarks"]["dscr"] == 1.25  # default


@pytest.mark.asyncio
async def test_score_risk():
    result = await score_risk(
        borrower_id="test-001",
        dscr=1.5,
        leverage_ratio=1.5,
        current_ratio=1.8,
        ebitda_margin=0.20,
        credit_history_score=750,
        collateral_value=1_000_000,
        loan_amount=500_000,
        years_in_business=10,
        industry_code="5411",
    )
    assert result["borrower_id"] == "test-001"
    assert 0 <= result["overall"] <= 100
    assert result["category"] in ("LOW", "MEDIUM", "HIGH")
    assert "breakdown" in result


@pytest.mark.asyncio
async def test_get_policy_rules():
    result = await get_policy_rules()
    assert "min_risk_score" in result
    assert "max_ltv" in result
    assert "weights" in result


@pytest.mark.asyncio
async def test_apply_policy_approve():
    result = await apply_policy(
        borrower_id="test-001",
        overall_risk_score=75.0,
        risk_category="LOW",
        loan_amount=500_000,
        collateral_value=1_000_000,
        dscr=1.5,
    )
    assert result["decision"] == "APPROVE"
    assert result["max_approved_amount"] == 500_000


@pytest.mark.asyncio
async def test_apply_policy_decline():
    result = await apply_policy(
        borrower_id="test-002",
        overall_risk_score=20.0,
        risk_category="HIGH",
        loan_amount=500_000,
        collateral_value=100_000,
        dscr=0.8,
    )
    assert result["decision"] == "DECLINE"


@pytest.mark.asyncio
async def test_format_recommendation():
    result = await format_recommendation(
        borrower_id="test-001",
        decision="APPROVE",
        rationale="All good",
        conditions=["Report quarterly"],
        risk_score=75.0,
    )
    assert "test-001" in result["formatted_report"]
    assert "APPROVE" in result["formatted_report"]
