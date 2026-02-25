"""Shared Pydantic schemas for the credit decisioning platform."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────────

class RiskCategory(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class CreditDecisionOutcome(str, Enum):
    APPROVE = "APPROVE"
    DECLINE = "DECLINE"
    REFER = "REFER"


class EvaluationStatus(str, Enum):
    PENDING = "PENDING"
    DOCUMENT_EXTRACTION = "DOCUMENT_EXTRACTION"
    FINANCIAL_ANALYSIS = "FINANCIAL_ANALYSIS"
    RISK_SCORING = "RISK_SCORING"
    DECISION = "DECISION"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class AgentHealth(str, Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    OFFLINE = "OFFLINE"


# ── Financial Data ─────────────────────────────────────────────────────────

class IncomeStatement(BaseModel):
    revenue: float = 0.0
    cost_of_goods_sold: float = 0.0
    gross_profit: float = 0.0
    operating_expenses: float = 0.0
    operating_income: float = 0.0
    interest_expense: float = 0.0
    net_income: float = 0.0
    depreciation_amortization: float = 0.0


class BalanceSheet(BaseModel):
    total_assets: float = 0.0
    current_assets: float = 0.0
    cash_and_equivalents: float = 0.0
    total_liabilities: float = 0.0
    current_liabilities: float = 0.0
    long_term_debt: float = 0.0
    total_equity: float = 0.0


class CashFlowStatement(BaseModel):
    operating_cash_flow: float = 0.0
    investing_cash_flow: float = 0.0
    financing_cash_flow: float = 0.0
    net_cash_flow: float = 0.0
    free_cash_flow: float = 0.0


class FinancialData(BaseModel):
    """Structured financial data extracted from documents."""
    borrower_id: str
    period: str = "FY2024"
    income_statement: IncomeStatement = Field(default_factory=IncomeStatement)
    balance_sheet: BalanceSheet = Field(default_factory=BalanceSheet)
    cash_flow: CashFlowStatement = Field(default_factory=CashFlowStatement)
    extraction_confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    source: str = "manual"


# ── Ratio Analysis ─────────────────────────────────────────────────────────

class MetricResult(str, Enum):
    PASS = "PASS"
    FLAG = "FLAG"
    FAIL = "FAIL"


class RatioMetric(BaseModel):
    name: str
    value: float
    benchmark: Optional[float] = None
    result: MetricResult = MetricResult.PASS
    notes: str = ""


class RatioAnalysis(BaseModel):
    """Financial ratio analysis results."""
    borrower_id: str
    dscr: RatioMetric
    leverage_ratio: RatioMetric
    current_ratio: RatioMetric
    ebitda_margin: RatioMetric
    overall_financial_health: MetricResult = MetricResult.PASS
    computed_at: datetime = Field(default_factory=datetime.utcnow)


# ── Risk Score ─────────────────────────────────────────────────────────────

class RiskBreakdown(BaseModel):
    credit_history: float = Field(default=0.0, ge=0.0, le=100.0)
    financial_strength: float = Field(default=0.0, ge=0.0, le=100.0)
    collateral_coverage: float = Field(default=0.0, ge=0.0, le=100.0)
    market_conditions: float = Field(default=0.0, ge=0.0, le=100.0)


class RiskScore(BaseModel):
    """Composite risk score with breakdown."""
    borrower_id: str
    overall: float = Field(ge=0.0, le=100.0)
    category: RiskCategory
    breakdown: RiskBreakdown
    scored_at: datetime = Field(default_factory=datetime.utcnow)


# ── Credit Decision ───────────────────────────────────────────────────────

class CreditDecision(BaseModel):
    """Final credit recommendation."""
    borrower_id: str
    decision: CreditDecisionOutcome
    rationale: str
    conditions: list[str] = Field(default_factory=list)
    risk_score: float = 0.0
    max_approved_amount: Optional[float] = None
    decided_at: datetime = Field(default_factory=datetime.utcnow)


# ── Borrower Profile ─────────────────────────────────────────────────────

class BorrowerProfile(BaseModel):
    borrower_id: str
    name: str = ""
    industry_code: str = "5411"
    years_in_business: int = 5
    credit_history_score: float = Field(default=700.0, ge=300.0, le=850.0)
    existing_debt: float = 0.0
    annual_revenue: float = 0.0


# ── Loan Request ──────────────────────────────────────────────────────────

class LoanRequest(BaseModel):
    borrower_id: str
    loan_amount: float
    loan_purpose: str = ""
    collateral_value: float = 0.0
    term_months: int = 60


# ── Credit Application (API input) ───────────────────────────────────────

class CreditApplication(BaseModel):
    """Top-level credit evaluation request."""
    borrower_id: str = Field(default_factory=lambda: str(uuid4())[:8])
    borrower_name: str = ""
    loan_amount: float
    loan_purpose: str = ""
    collateral_value: float = 0.0
    industry_code: str = "5411"
    financial_docs: list[str] = Field(
        default_factory=list,
        description="Base64-encoded documents or file paths",
    )
    years_in_business: int = 5
    credit_history_score: float = 700.0
    existing_debt: float = 0.0
    annual_revenue: float = 0.0


# ── Evaluation Result (API output) ───────────────────────────────────────

class EvaluationResult(BaseModel):
    """Full evaluation result stored in Redis."""
    task_id: str
    status: EvaluationStatus = EvaluationStatus.PENDING
    application: Optional[CreditApplication] = None
    financial_data: Optional[FinancialData] = None
    ratio_analysis: Optional[RatioAnalysis] = None
    risk_score: Optional[RiskScore] = None
    credit_decision: Optional[CreditDecision] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
