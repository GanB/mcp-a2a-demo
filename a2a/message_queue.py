"""In-process async message queue for agent-to-agent communication."""

from __future__ import annotations

import asyncio
import logging
from typing import Optional

from a2a.protocol import A2AMessage

logger = logging.getLogger(__name__)


class MessageQueue:
    """Async message queue backed by asyncio.Queue.

    Each agent has its own inbox queue. Messages are routed by ``to_agent``.
    """

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[A2AMessage]] = {}

    def _ensure_queue(self, agent_id: str) -> asyncio.Queue[A2AMessage]:
        if agent_id not in self._queues:
            self._queues[agent_id] = asyncio.Queue()
        return self._queues[agent_id]

    async def send(self, message: A2AMessage) -> None:
        """Deliver a message to the target agent's inbox."""
        queue = self._ensure_queue(message.to_agent)
        await queue.put(message)
        logger.debug(
            "Message %s: %s -> %s (task=%s)",
            message.message_id,
            message.from_agent,
            message.to_agent,
            message.task_id,
        )

    async def receive(
        self,
        agent_id: str,
        timeout: Optional[float] = 30.0,
    ) -> A2AMessage:
        """Wait for the next message in an agent's inbox."""
        queue = self._ensure_queue(agent_id)
        return await asyncio.wait_for(queue.get(), timeout=timeout)

    def pending_count(self, agent_id: str) -> int:
        queue = self._queues.get(agent_id)
        return queue.qsize() if queue else 0


# Singleton message queue shared across the application
message_queue = MessageQueue()
