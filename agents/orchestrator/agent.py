"""OrchestratorAgent — Master orchestrator for the credit decisioning pipeline.

Receives credit application payload, spawns and coordinates child agents
via A2A protocol, aggregates results and produces final decisioning report.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any
from uuid import uuid4

from strands import Agent, tool

from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, registry
from a2a.router import send_and_wait
from shared.config import get_settings
from shared.schemas import (
    CreditApplication,
    EvaluationResult,
    EvaluationStatus,
)

logger = logging.getLogger(__name__)

AGENT_ID = "orchestrator"


# ── Strands Tools ──────────────────────────────────────────────────────────

@tool
def route_to_agent(agent_id: str, task_id: str, payload: str) -> dict:
    """Route a task payload to a specific child agent via A2A protocol.

    Args:
        agent_id: Target agent identifier (document_agent, financial_agent, risk_agent, decision_agent)
        task_id: Unique task identifier for tracking
        payload: JSON string of the payload to send

    Returns:
        Response payload from the target agent
    """
    import asyncio
    import json

    parsed_payload = json.loads(payload) if isinstance(payload, str) else payload

    loop = asyncio.new_event_loop()
    try:
        response = loop.run_until_complete(
            send_and_wait(
                from_agent=AGENT_ID,
                to_agent=agent_id,
                task_id=task_id,
                payload=parsed_payload,
            )
        )
        return response.payload
    finally:
        loop.close()


@tool
def aggregate_results(results: str) -> dict:
    """Aggregate results from all child agents into a final report.

    Args:
        results: JSON string containing results from all pipeline stages

    Returns:
        Aggregated evaluation result
    """
    import json

    parsed = json.loads(results) if isinstance(results, str) else results
    return {
        "status": "COMPLETED",
        "stages_completed": len(parsed),
        "results": parsed,
    }


# ── Agent Factory ──────────────────────────────────────────────────────────

def create_orchestrator_agent() -> Agent:
    """Create and configure the OrchestratorAgent."""
    settings = get_settings()

    system_prompt = (
        "You are the Orchestrator Agent for a credit decisioning pipeline. "
        "Your role is to coordinate four child agents in sequence:\n"
        "1. document_agent — Extract financial data from documents\n"
        "2. financial_agent — Compute financial ratios\n"
        "3. risk_agent — Score risk factors\n"
        "4. decision_agent — Apply credit policy and produce final decision\n\n"
        "Use route_to_agent to send tasks to each agent, passing the output "
        "of one as input to the next. Use aggregate_results to compile the "
        "final evaluation report."
    )

    if settings.mock_aws:
        agent = Agent(
            system_prompt=system_prompt,
            tools=[route_to_agent, aggregate_results],
        )
    else:
        agent = Agent(
            system_prompt=system_prompt,
            model="us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            tools=[route_to_agent, aggregate_results],
        )

    return agent


# ── Pipeline Execution (direct, no LLM) ───────────────────────────────────

async def run_pipeline(
    application: CreditApplication,
    task_id: str,
    status_callback: Any = None,
) -> EvaluationResult:
    """Execute the full credit evaluation pipeline.

    This runs the agent chain directly (without LLM orchestration) for
    deterministic, fast execution. The Strands agent is available for
    interactive/conversational use.
    """
    result = EvaluationResult(
        task_id=task_id,
        application=application,
        status=EvaluationStatus.PENDING,
    )

    async def update_status(status: EvaluationStatus):
        result.status = status
        result.updated_at = datetime.utcnow()
        if status_callback:
            await status_callback(task_id, result)

    try:
        # Stage 1: Document extraction
        await update_status(EvaluationStatus.DOCUMENT_EXTRACTION)
        doc_response = await send_and_wait(
            from_agent=AGENT_ID,
            to_agent="document_agent",
            task_id=task_id,
            payload={
                "borrower_id": application.borrower_id,
                "document_path": application.financial_docs[0] if application.financial_docs else "mock.pdf",
            },
        )
        if doc_response.message_type == MessageType.ERROR:
            raise RuntimeError(f"DocumentAgent error: {doc_response.payload.get('error')}")
        financial_data = doc_response.payload.get("financial_data", {})
        from shared.schemas import FinancialData
        result.financial_data = FinancialData(**financial_data)

        # Stage 2: Financial analysis
        await update_status(EvaluationStatus.FINANCIAL_ANALYSIS)
        fin_response = await send_and_wait(
            from_agent=AGENT_ID,
            to_agent="financial_agent",
            task_id=task_id,
            payload={
                "borrower_id": application.borrower_id,
                "financial_data": financial_data,
            },
        )
        if fin_response.message_type == MessageType.ERROR:
            raise RuntimeError(f"FinancialAgent error: {fin_response.payload.get('error')}")
        ratio_analysis = fin_response.payload.get("ratio_analysis", {})
        from shared.schemas import RatioAnalysis
        result.ratio_analysis = RatioAnalysis(**ratio_analysis)

        # Stage 3: Risk scoring
        await update_status(EvaluationStatus.RISK_SCORING)
        risk_response = await send_and_wait(
            from_agent=AGENT_ID,
            to_agent="risk_agent",
            task_id=task_id,
            payload={
                "borrower_id": application.borrower_id,
                "ratio_analysis": ratio_analysis,
                "borrower_profile": {
                    "credit_history_score": application.credit_history_score,
                    "collateral_value": application.collateral_value,
                    "loan_amount": application.loan_amount,
                    "years_in_business": application.years_in_business,
                    "industry_code": application.industry_code,
                },
            },
        )
        if risk_response.message_type == MessageType.ERROR:
            raise RuntimeError(f"RiskAgent error: {risk_response.payload.get('error')}")
        risk_score = risk_response.payload.get("risk_score", {})
        from shared.schemas import RiskScore
        result.risk_score = RiskScore(**risk_score)

        # Stage 4: Credit decision
        await update_status(EvaluationStatus.DECISION)
        decision_response = await send_and_wait(
            from_agent=AGENT_ID,
            to_agent="decision_agent",
            task_id=task_id,
            payload={
                "borrower_id": application.borrower_id,
                "risk_score": risk_score,
                "loan_request": {
                    "loan_amount": application.loan_amount,
                    "collateral_value": application.collateral_value,
                },
                "dscr": ratio_analysis.get("dscr", {}).get("value", 0),
            },
        )
        if decision_response.message_type == MessageType.ERROR:
            raise RuntimeError(f"DecisionAgent error: {decision_response.payload.get('error')}")
        credit_decision = decision_response.payload.get("credit_decision", {})
        from shared.schemas import CreditDecision
        result.credit_decision = CreditDecision(**credit_decision)

        await update_status(EvaluationStatus.COMPLETED)

    except Exception as e:
        logger.exception("[Orchestrator] Pipeline failed for task %s", task_id)
        result.status = EvaluationStatus.FAILED
        # Sanitize error — log full detail server-side, return generic message
        result.error = "Pipeline processing failed. See server logs for details."
        result.updated_at = datetime.utcnow()
        if status_callback:
            await status_callback(task_id, result)

    return result


# ── Registration ───────────────────────────────────────────────────────────

def register():
    """Register the OrchestratorAgent in the A2A registry."""
    from a2a.router import register_handler

    async def handle_message(message: A2AMessage) -> A2AMessage:
        logger.info("[Orchestrator] Received task %s", message.task_id)
        app_data = message.payload.get("application", {})
        application = CreditApplication(**app_data)
        evaluation = await run_pipeline(application, message.task_id)
        return message.reply(payload=evaluation.model_dump(mode="json"))

    registry.register(AgentRegistration(
        agent_id=AGENT_ID,
        name="Orchestrator Agent",
        description="Coordinates the full credit evaluation pipeline",
        capabilities=[
            AgentCapability(
                name="route_to_agent",
                description="Route tasks to child agents via A2A",
            ),
            AgentCapability(
                name="aggregate_results",
                description="Aggregate results from all pipeline stages",
            ),
        ],
    ))
    register_handler(AGENT_ID, handle_message)
    logger.info("OrchestratorAgent registered")
