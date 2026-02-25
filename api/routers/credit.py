"""Credit evaluation API endpoints."""

from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from agents.orchestrator.agent import run_pipeline
from api.models.requests import CreditEvaluationRequest, TaskStatusResponse
from api.rate_limit import limiter
from api.security import audit_log, require_api_key
from api.store import get_result, save_result, update_status_callback
from shared.schemas import CreditApplication, EvaluationResult, EvaluationStatus

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/credit", tags=["credit"])


async def _run_evaluation(task_id: str, application: CreditApplication):
    """Background task that runs the full evaluation pipeline."""
    try:
        result = await run_pipeline(
            application=application,
            task_id=task_id,
            status_callback=update_status_callback,
        )
        await save_result(task_id, result)
    except Exception:
        logger.exception("Pipeline background task failed for %s", task_id)
        error_result = EvaluationResult(
            task_id=task_id,
            application=application,
            status=EvaluationStatus.FAILED,
            error="Internal processing error",
        )
        await save_result(task_id, error_result)


@router.post("/evaluate")
@limiter.limit("20/minute")
async def evaluate_credit(
    request: Request,
    body: CreditEvaluationRequest,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(require_api_key),
):
    """Submit a credit application for evaluation.

    Triggers the full agent chain (document -> financial -> risk -> decision)
    and returns a task_id for polling.
    """
    task_id = str(uuid4())
    borrower_id = body.borrower_id or str(uuid4())[:8]

    application = CreditApplication(
        borrower_id=borrower_id,
        borrower_name=body.borrower_name,
        loan_amount=body.loan_amount,
        loan_purpose=body.loan_purpose,
        collateral_value=body.collateral_value,
        industry_code=body.industry_code,
        financial_docs=body.financial_docs,
        years_in_business=body.years_in_business,
        credit_history_score=body.credit_history_score,
        existing_debt=body.existing_debt,
        annual_revenue=body.annual_revenue,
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

    audit_log("credit_evaluate", request=request, api_key=api_key,
              detail=f"task_id={task_id} borrower={borrower_id}")

    return {
        "task_id": task_id,
        "status": "PENDING",
        "message": "Credit evaluation started. Poll /credit/{task_id} for status.",
    }


@router.get("/{task_id}")
@limiter.limit("120/minute")
async def get_evaluation_status(
    task_id: str,
    request: Request,
    api_key: str = Depends(require_api_key),
):
    """Poll evaluation status."""
    result = await get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskStatusResponse(
        task_id=task_id,
        status=result.status.value,
        error="Processing error" if result.error else None,
    )


@router.get("/{task_id}/report")
@limiter.limit("60/minute")
async def get_credit_report(
    task_id: str,
    request: Request,
    api_key: str = Depends(require_api_key),
):
    """Get the full credit evaluation report."""
    result = await get_result(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Task not found")

    if result.status not in (EvaluationStatus.COMPLETED, EvaluationStatus.FAILED):
        return {
            "task_id": task_id,
            "status": result.status.value,
            "message": "Evaluation still in progress",
        }

    audit_log("credit_report_accessed", request=request, api_key=api_key,
              detail=f"task_id={task_id}")

    return result.model_dump(mode="json")
