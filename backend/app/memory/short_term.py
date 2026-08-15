"""Short-term memory — Redis-backed, scoped to a single pipeline run.

Stores: current research state, active agent state, conversation thread,
task context, meeting context. Keyed by run_id, TTL-based expiry.
Does NOT need to survive process restarts.
"""

import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger("salespilot.memory.short_term")

# Default TTL: 1 hour (ephemeral by design)
DEFAULT_TTL_SECONDS = 3600


class ShortTermMemory:
    """Redis-backed short-term memory for active pipeline runs."""

    def __init__(self, redis_client: aioredis.Redis | None = None):
        self._redis = redis_client

    async def _get_client(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(settings.redis_url)
        return self._redis

    def _key(self, run_id: str, field: str) -> str:
        return f"salespilot:run:{run_id}:{field}"

    async def get(self, run_id: str, field: str) -> Any | None:
        """Retrieve a field from the run's short-term memory."""
        client = await self._get_client()
        raw = await client.get(self._key(run_id, field))
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return raw.decode() if isinstance(raw, bytes) else raw

    async def set(
        self,
        run_id: str,
        field: str,
        value: Any,
        ttl: int = DEFAULT_TTL_SECONDS,
    ) -> None:
        """Store a field in the run's short-term memory with TTL."""
        client = await self._get_client()
        serialized = json.dumps(value, default=str)
        await client.set(self._key(run_id, field), serialized, ex=ttl)
        logger.debug("STM set: %s/%s (ttl=%ds)", run_id, field, ttl)

    async def delete(self, run_id: str, field: str) -> None:
        """Remove a field from short-term memory."""
        client = await self._get_client()
        await client.delete(self._key(run_id, field))

    async def clear_run(self, run_id: str) -> None:
        """Clear all short-term memory for a pipeline run."""
        client = await self._get_client()
        pattern = f"salespilot:run:{run_id}:*"
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor, match=pattern, count=100)
            if keys:
                await client.delete(*keys)
            if cursor == 0:
                break
        logger.info("STM cleared for run %s", run_id)

    async def get_run_state(self, run_id: str) -> dict[str, Any]:
        """Get a snapshot of all short-term memory for a run."""
        client = await self._get_client()
        pattern = f"salespilot:run:{run_id}:*"
        state: dict[str, Any] = {}
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor, match=pattern, count=100)
            for key in keys:
                field = key.decode().split(":")[-1] if isinstance(key, bytes) else key.split(":")[-1]
                raw = await client.get(key)
                try:
                    state[field] = json.loads(raw) if raw else None
                except (json.JSONDecodeError, TypeError):
                    state[field] = raw.decode() if isinstance(raw, bytes) else raw
            if cursor == 0:
                break
        return state


# Module-level singleton — initialized lazily
short_term_memory = ShortTermMemory()
