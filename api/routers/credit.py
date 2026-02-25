"""Credit evaluation API endpoints."""

from __future__ import annotations

import asyncio
import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException

from agents.orchestrator.agent import run_pipeline
from api.models.requests import CreditEvaluationRequest, TaskStatusResponse
from api.store import get_result, save_result, update_status_callback
from shared.schemas import CreditApplication, EvaluationResult, EvaluationStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/credit", tags=["credit"])


async def _run_evaluation(task_id: str, application: CreditApplication):
    """Background task that runs the full evaluation pipeline."""
    result = await run_pipeline(
        application=application,
        task_id=task_id,
        status_callback=update_status_callback,
    )
    await save_result(task_id, result)


@router.post("/evaluate")
async def evaluate_credit(
    request: CreditEvaluationRequest,
    background_tasks: BackgroundTasks,
):
    """Submit a credit application for evaluation.

    Triggers the full agent chain (document → financial → risk → decision)
    and returns a task_id for polling.
    """
    task_id = str(uuid4())[:12]
    borrower_id = request.borrower_id or str(uuid4())[:8]

    application = CreditApplication(
        borrower_id=borrower_id,
        borrower_name=request.borrower_name,
        loan_amount=request.loan_amount,
        loan_purpose=request.loan_purpose,
        collateral_value=request.collateral_value,
        industry_code=request.industry_code,
        financial_docs=request.financial_docs,
        years_in_business=request.years_in_business,
        credit_history_score=request.credit_history_score,
        existing_debt=request.existing_debt,
        annual_revenue=request.annual_revenue,
    )

    # Save initial pending state
    initial = EvaluationResult(
        task_id=task_id,
        application=application,
        status=EvaluationStatus.PENDING,
    )
    await save_result(task_id, initial)

    # Run pipeline in background
    background_tasks.add_task(_run_evaluation, task_id, application)

    return {
        "task_id": task_id,
        "status": "PENDING",
        "message": "Credit evaluation started. Poll /credit/{task_id} for status.",
    }


@router.get("/{task_id}")
async def get_evaluation_status(task_id: str):
    """Poll evaluation status."""
    result = await get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    return TaskStatusResponse(
        task_id=task_id,
        status=result.status.value,
        error=result.error,
    )


@router.get("/{task_id}/report")
async def get_credit_report(task_id: str):
    """Get the full credit evaluation report."""
    result = await get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    if result.status not in (EvaluationStatus.COMPLETED, EvaluationStatus.FAILED):
        return {
            "task_id": task_id,
            "status": result.status.value,
            "message": "Evaluation still in progress",
        }

    return result.model_dump(mode="json")
