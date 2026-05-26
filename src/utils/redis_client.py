"""Async Redis client wrapper."""
from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis_async

from src.config import settings

_client: redis_async.Redis | None = None


def get_redis() -> redis_async.Redis:
    global _client
    if _client is None:
        _client = redis_async.from_url(settings.redis_url, decode_responses=True)
    return _client


async def cache_get(key: str) -> Any | None:
    raw = await get_redis().get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return raw


async def cache_set(key: str, value: Any, ttl: int | None = None) -> None:
    ttl = ttl if ttl is not None else settings.cache_ttl_seconds
    payload = value if isinstance(value, str) else json.dumps(value, default=str)
    await get_redis().set(key, payload, ex=ttl)


async def cache_delete(key: str) -> None:
    await get_redis().delete(key)


async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
    _client = None
