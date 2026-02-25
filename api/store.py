"""Task result storage — Redis-backed with in-memory fallback."""

from __future__ import annotations

import json
import logging
from typing import Optional

from shared.schemas import EvaluationResult

logger = logging.getLogger(__name__)

# In-memory store (used when Redis is unavailable)
_memory_store: dict[str, str] = {}

# Redis client (lazy-initialized)
_redis_client = None


async def _get_redis():
    """Attempt to connect to Redis; return None if unavailable."""
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    try:
        import redis.asyncio as aioredis
        from shared.config import get_settings

        settings = get_settings()
        client = aioredis.from_url(settings.redis_url, decode_responses=True)
        await client.ping()
        _redis_client = client
        # Log connection without exposing password
        logger.info("Connected to Redis")
        return client
    except Exception:
        logger.warning("Redis unavailable — using in-memory store")
        return None


async def save_result(task_id: str, result: EvaluationResult) -> None:
    """Persist an evaluation result."""
    data = result.model_dump_json()
    redis = await _get_redis()
    if redis:
        await redis.set(f"task:{task_id}", data, ex=3600)
    else:
        _memory_store[task_id] = data


async def get_result(task_id: str) -> Optional[EvaluationResult]:
    """Retrieve an evaluation result by task ID."""
    redis = await _get_redis()
    if redis:
        data = await redis.get(f"task:{task_id}")
    else:
        data = _memory_store.get(task_id)

    if data is None:
        return None

    return EvaluationResult.model_validate_json(data)


async def update_status_callback(task_id: str, result: EvaluationResult) -> None:
    """Callback for the orchestrator to persist intermediate status updates."""
    await save_result(task_id, result)
