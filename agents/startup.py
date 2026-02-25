"""Agent startup — registers all agents with the A2A system."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def register_all_agents() -> None:
    """Register all agents with the A2A router and registry."""
    from agents.document_agent.agent import register as register_document
    from agents.financial_agent.agent import register as register_financial
    from agents.risk_agent.agent import register as register_risk
    from agents.decision_agent.agent import register as register_decision
    from agents.orchestrator.agent import register as register_orchestrator

    register_document()
    register_financial()
    register_risk()
    register_decision()
    register_orchestrator()

    logger.info("All agents registered successfully")
