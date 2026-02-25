"""A2A (Agent-to-Agent) message envelope schema."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class MessageType(str, Enum):
    REQUEST = "REQUEST"
    RESPONSE = "RESPONSE"
    ERROR = "ERROR"
    STATUS = "STATUS"


class A2AMessage(BaseModel):
    """Standard message envelope for all agent-to-agent communication."""

    message_id: str = Field(default_factory=lambda: str(uuid4()))
    from_agent: str
    to_agent: str
    task_id: str
    message_type: MessageType
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    def reply(
        self,
        payload: dict[str, Any],
        message_type: MessageType = MessageType.RESPONSE,
    ) -> "A2AMessage":
        """Create a reply message with swapped from/to."""
        return A2AMessage(
            from_agent=self.to_agent,
            to_agent=self.from_agent,
            task_id=self.task_id,
            message_type=message_type,
            payload=payload,
        )

    def error_reply(self, error: str) -> "A2AMessage":
        return self.reply(
            payload={"error": error},
            message_type=MessageType.ERROR,
        )
