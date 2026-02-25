"""Pydantic models for MCP tool input/output schemas."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ── Tool Metadata ──────────────────────────────────────────────────────────

class ToolParameter(BaseModel):
    type: str = "string"
    description: str = ""


class ToolInputSchema(BaseModel):
    type: str = "object"
    properties: dict[str, ToolParameter] = Field(default_factory=dict)
    required: list[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    name: str
    description: str
    inputSchema: ToolInputSchema


# ── Document Tools I/O ─────────────────────────────────────────────────────

class ExtractFinancialsInput(BaseModel):
    document_path: str = Field(description="Path or base64 content of financial document")
    borrower_id: str = Field(default="unknown")


class ParsePdfInput(BaseModel):
    pdf_content: str = Field(description="Base64-encoded PDF content")


# ── Financial Tools I/O ────────────────────────────────────────────────────

class CalculateRatiosInput(BaseModel):
    borrower_id: str
    revenue: float = 0.0
    cost_of_goods_sold: float = 0.0
    operating_expenses: float = 0.0
    interest_expense: float = 0.0
    depreciation_amortization: float = 0.0
    net_income: float = 0.0
    total_assets: float = 0.0
    current_assets: float = 0.0
    total_liabilities: float = 0.0
    current_liabilities: float = 0.0
    long_term_debt: float = 0.0
    operating_cash_flow: float = 0.0


class GetBenchmarksInput(BaseModel):
    industry_code: str = Field(default="5411")


# ── Risk Tools I/O ─────────────────────────────────────────────────────────

class ScoreRiskInput(BaseModel):
    borrower_id: str
    dscr: float = 0.0
    leverage_ratio: float = 0.0
    current_ratio: float = 0.0
    ebitda_margin: float = 0.0
    credit_history_score: float = 700.0
    collateral_value: float = 0.0
    loan_amount: float = 0.0
    years_in_business: int = 5
    industry_code: str = "5411"


class GetPolicyRulesInput(BaseModel):
    """No inputs required — returns current credit policy."""
    pass


# ── Decision Tools I/O ────────────────────────────────────────────────────

class ApplyPolicyInput(BaseModel):
    borrower_id: str
    overall_risk_score: float = 0.0
    risk_category: str = "MEDIUM"
    loan_amount: float = 0.0
    collateral_value: float = 0.0
    dscr: float = 0.0


class FormatRecommendationInput(BaseModel):
    borrower_id: str
    decision: str = "REFER"
    rationale: str = ""
    conditions: list[str] = Field(default_factory=list)
    risk_score: float = 0.0
