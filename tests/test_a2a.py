"""Tests for A2A protocol and routing."""

import pytest
import asyncio
from a2a.protocol import A2AMessage, MessageType
from a2a.registry import AgentCapability, AgentRegistration, AgentRegistry
from a2a.router import register_handler, route_message
from a2a.message_queue import MessageQueue


def test_a2a_message_creation():
    msg = A2AMessage(
        from_agent="orchestrator",
        to_agent="document_agent",
        task_id="task-001",
        message_type=MessageType.REQUEST,
        payload={"document_path": "test.pdf"},
    )
    assert msg.from_agent == "orchestrator"
    assert msg.to_agent == "document_agent"
    assert msg.message_id  # auto-generated


def test_a2a_message_reply():
    msg = A2AMessage(
        from_agent="orchestrator",
        to_agent="document_agent",
        task_id="task-001",
        message_type=MessageType.REQUEST,
        payload={},
    )
    reply = msg.reply(payload={"result": "ok"})
    assert reply.from_agent == "document_agent"
    assert reply.to_agent == "orchestrator"
    assert reply.task_id == "task-001"
    assert reply.message_type == MessageType.RESPONSE


def test_a2a_error_reply():
    msg = A2AMessage(
        from_agent="a",
        to_agent="b",
        task_id="t-1",
        message_type=MessageType.REQUEST,
    )
    err = msg.error_reply("something broke")
    assert err.message_type == MessageType.ERROR
    assert err.payload["error"] == "something broke"


def test_agent_registry():
    reg = AgentRegistry()
    reg.register(AgentRegistration(
        agent_id="test_agent",
        name="Test Agent",
        capabilities=[AgentCapability(name="test", description="test cap")],
    ))
    assert reg.get("test_agent") is not None
    assert reg.is_healthy("test_agent") is True
    assert len(reg.list_agents()) == 1

    reg.set_health("test_agent", False)
    assert reg.is_healthy("test_agent") is False

    reg.unregister("test_agent")
    assert reg.get("test_agent") is None


@pytest.mark.asyncio
async def test_message_queue():
    mq = MessageQueue()
    msg = A2AMessage(
        from_agent="a",
        to_agent="b",
        task_id="t-1",
        message_type=MessageType.REQUEST,
        payload={"data": "test"},
    )
    await mq.send(msg)
    assert mq.pending_count("b") == 1

    received = await mq.receive("b", timeout=1.0)
    assert received.payload["data"] == "test"
    assert mq.pending_count("b") == 0


@pytest.mark.asyncio
async def test_route_message_unknown_agent():
    msg = A2AMessage(
        from_agent="a",
        to_agent="nonexistent_agent_xyz",
        task_id="t-1",
        message_type=MessageType.REQUEST,
    )
    response = await route_message(msg)
    assert response.message_type == MessageType.ERROR
    assert "Unknown agent" in response.payload.get("error", "")
