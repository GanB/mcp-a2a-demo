"""API request/response models."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class CreditEvaluationRequest(BaseModel):
    """POST /api/v1/credit/evaluate request body."""
    borrower_id: Optional[str] = None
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


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    error: Optional[str] = None


class AgentStatusResponse(BaseModel):
    agent_id: str
    name: str
    healthy: bool
    description: str = ""
