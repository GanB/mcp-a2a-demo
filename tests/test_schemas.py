"""Tests for shared schemas."""

import pytest
from shared.schemas import (
    BalanceSheet,
    BorrowerProfile,
    CashFlowStatement,
    CreditApplication,
    CreditDecision,
    CreditDecisionOutcome,
    EvaluationResult,
    EvaluationStatus,
    FinancialData,
    IncomeStatement,
    LoanRequest,
    MetricResult,
    RatioAnalysis,
    RatioMetric,
    RiskBreakdown,
    RiskCategory,
    RiskScore,
)


def test_financial_data_defaults():
    fd = FinancialData(borrower_id="test-001")
    assert fd.borrower_id == "test-001"
    assert fd.income_statement.revenue == 0.0
    assert fd.balance_sheet.total_assets == 0.0
    assert fd.extraction_confidence == 1.0


def test_ratio_analysis():
    ra = RatioAnalysis(
        borrower_id="test-001",
        dscr=RatioMetric(name="DSCR", value=1.5, result=MetricResult.PASS),
        leverage_ratio=RatioMetric(name="Leverage", value=2.0, result=MetricResult.PASS),
        current_ratio=RatioMetric(name="Current", value=1.8, result=MetricResult.PASS),
        ebitda_margin=RatioMetric(name="EBITDA", value=0.20, result=MetricResult.PASS),
    )
    assert ra.overall_financial_health == MetricResult.PASS
    assert ra.dscr.value == 1.5


def test_risk_score():
    rs = RiskScore(
        borrower_id="test-001",
        overall=72.5,
        category=RiskCategory.LOW,
        breakdown=RiskBreakdown(
            credit_history=80.0,
            financial_strength=75.0,
            collateral_coverage=65.0,
            market_conditions=70.0,
        ),
    )
    assert rs.category == RiskCategory.LOW
    assert rs.overall == 72.5


def test_credit_decision():
    cd = CreditDecision(
        borrower_id="test-001",
        decision=CreditDecisionOutcome.APPROVE,
        rationale="All criteria met",
        conditions=["Quarterly reporting required"],
    )
    assert cd.decision == CreditDecisionOutcome.APPROVE
    assert len(cd.conditions) == 1


def test_credit_application():
    app = CreditApplication(loan_amount=500_000)
    assert app.loan_amount == 500_000
    assert app.borrower_id  # auto-generated


def test_evaluation_result():
    er = EvaluationResult(task_id="task-001")
    assert er.status == EvaluationStatus.PENDING
    assert er.credit_decision is None


def test_risk_score_validation():
    with pytest.raises(Exception):
        RiskScore(
            borrower_id="test",
            overall=150.0,  # exceeds max
            category=RiskCategory.LOW,
            breakdown=RiskBreakdown(),
        )
