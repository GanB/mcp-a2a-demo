"""A2A message router — dispatches messages to the correct agent handler."""

from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from a2a.message_queue import message_queue
from a2a.protocol import A2AMessage, MessageType
from a2a.registry import registry

logger = logging.getLogger(__name__)

# Type alias for agent handler functions
AgentHandler = Callable[[A2AMessage], Awaitable[A2AMessage]]

# Maps agent_id → handler coroutine
_handlers: dict[str, AgentHandler] = {}


def register_handler(agent_id: str, handler: AgentHandler) -> None:
    """Register an async handler function for an agent."""
    _handlers[agent_id] = handler
    logger.info("Registered handler for agent: %s", agent_id)


async def route_message(message: A2AMessage) -> A2AMessage:
    """Route an A2A message to the appropriate agent handler.

    1. Looks up the handler for ``message.to_agent``
    2. Calls the handler with the message
    3. Returns the response message
    """
    target = message.to_agent

    if target not in _handlers:
        logger.error("No handler registered for agent: %s", target)
        return message.error_reply(f"Unknown agent: {target}")

    if not registry.is_healthy(target):
        logger.warning("Agent %s is unhealthy — routing anyway", target)

    handler = _handlers[target]
    try:
        response = await handler(message)
        return response
    except Exception as exc:
        logger.exception("Handler for %s raised an error", target)
        return message.error_reply(str(exc))


async def send_and_wait(
    from_agent: str,
    to_agent: str,
    task_id: str,
    payload: dict[str, Any],
) -> A2AMessage:
    """Convenience: build a REQUEST message, route it, return the response."""
    msg = A2AMessage(
        from_agent=from_agent,
        to_agent=to_agent,
        task_id=task_id,
        message_type=MessageType.REQUEST,
        payload=payload,
    )
    return await route_message(msg)
