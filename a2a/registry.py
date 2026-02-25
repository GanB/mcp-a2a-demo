"""Agent registry — tracks registered agents and their capabilities."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class AgentCapability(BaseModel):
    name: str
    description: str = ""
    input_schema: dict[str, Any] = Field(default_factory=dict)


class AgentRegistration(BaseModel):
    agent_id: str
    name: str
    description: str = ""
    endpoint: str = ""
    capabilities: list[AgentCapability] = Field(default_factory=list)
    healthy: bool = True


class AgentRegistry:
    """In-process agent registry."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentRegistration] = {}

    def register(self, registration: AgentRegistration) -> None:
        self._agents[registration.agent_id] = registration

    def unregister(self, agent_id: str) -> None:
        self._agents.pop(agent_id, None)

    def get(self, agent_id: str) -> Optional[AgentRegistration]:
        return self._agents.get(agent_id)

    def list_agents(self) -> list[AgentRegistration]:
        return list(self._agents.values())

    def is_healthy(self, agent_id: str) -> bool:
        agent = self._agents.get(agent_id)
        return agent.healthy if agent else False

    def set_health(self, agent_id: str, healthy: bool) -> None:
        agent = self._agents.get(agent_id)
        if agent:
            agent.healthy = healthy


# Singleton registry shared across the application
registry = AgentRegistry()
