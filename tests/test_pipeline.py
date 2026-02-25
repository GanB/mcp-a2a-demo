"""Integration test for the full agent pipeline."""

import pytest
from agents.startup import register_all_agents
from agents.orchestrator.agent import run_pipeline
from shared.schemas import CreditApplication, EvaluationStatus


@pytest.fixture(scope="module", autouse=True)
def setup_agents():
    register_all_agents()


@pytest.mark.asyncio
async def test_full_pipeline():
    """Run the complete credit evaluation pipeline end-to-end."""
    application = CreditApplication(
        borrower_id="integ-001",
        borrower_name="Integration Test Corp",
        loan_amount=500_000,
        loan_purpose="Working capital",
        collateral_value=750_000,
        industry_code="5411",
        years_in_business=8,
        credit_history_score=720,
        annual_revenue=5_000_000,
    )

    result = await run_pipeline(application, task_id="test-pipeline-001")

    assert result.status == EvaluationStatus.COMPLETED
    assert result.financial_data is not None
    assert result.ratio_analysis is not None
    assert result.risk_score is not None
    assert result.credit_decision is not None
    assert result.credit_decision.decision in ("APPROVE", "DECLINE", "REFER")
    assert result.error is None


@pytest.mark.asyncio
async def test_pipeline_with_high_risk():
    """Test pipeline with inputs that should result in higher risk."""
    application = CreditApplication(
        borrower_id="integ-002",
        borrower_name="Risky Ventures LLC",
        loan_amount=2_000_000,
        loan_purpose="Expansion",
        collateral_value=500_000,  # low collateral relative to loan
        industry_code="9999",
        years_in_business=1,
        credit_history_score=550,
        annual_revenue=1_000_000,
    )

    result = await run_pipeline(application, task_id="test-pipeline-002")

    assert result.status == EvaluationStatus.COMPLETED
    assert result.risk_score is not None
    # With low credit score, high LTV, and short business history,
    # risk should be medium or high
    assert result.risk_score.category in ("MEDIUM", "HIGH")
