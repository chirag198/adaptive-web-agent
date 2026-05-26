"""Multi-level caching for aggressive token reduction.

Layers:
1. In-memory LRU (per-process, sub-millisecond)
2. Redis (cross-process, millisecond)
3. Postgres CacheMetadata (analytics + cleanup, not a hot-path)
"""
from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from typing import Any

from src.utils.logging import get_logger
from src.utils.metrics import cache_hits_total, cache_misses_total, tokens_saved_total
from src.utils.redis_client import cache_delete, cache_get, cache_set

logger = get_logger(__name__)


class _LRU:
    def __init__(self, maxsize: int = 1024):
        self._d: OrderedDict[str, Any] = OrderedDict()
        self.maxsize = maxsize

    def get(self, key: str) -> Any | None:
        if key in self._d:
            self._d.move_to_end(key)
            return self._d[key]
        return None

    def set(self, key: str, value: Any) -> None:
        self._d[key] = value
        self._d.move_to_end(key)
        while len(self._d) > self.maxsize:
            self._d.popitem(last=False)

    def delete(self, key: str) -> None:
        self._d.pop(key, None)


class CacheService:
    """Unified caching facade used by every other service."""

    def __init__(self) -> None:
        self._memory = _LRU(maxsize=2048)

    @staticmethod
    def make_key(*parts: str, prefix: str = "awa") -> str:
        raw = "|".join(str(p) for p in parts)
        return f"{prefix}:{hashlib.sha256(raw.encode()).hexdigest()[:32]}"

    async def get(self, key: str, cache_type: str = "generic") -> Any | None:
        hit = self._memory.get(key)
        if hit is not None:
            cache_hits_total.labels(cache_type=f"{cache_type}_memory").inc()
            return hit
        redis_hit = await cache_get(key)
        if redis_hit is not None:
            self._memory.set(key, redis_hit)
            cache_hits_total.labels(cache_type=f"{cache_type}_redis").inc()
            return redis_hit
        cache_misses_total.labels(cache_type=cache_type).inc()
        return None

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | None = None,
        cache_type: str = "generic",
    ) -> None:
        self._memory.set(key, value)
        await cache_set(key, value, ttl=ttl)

    async def invalidate(self, key: str) -> None:
        self._memory.delete(key)
        await cache_delete(key)

    # ---- Specialized caches ----

    async def get_form_pattern(self, domain: str, url_pattern: str) -> dict | None:
        return await self.get(self.make_key("form_pattern", domain, url_pattern), "form_pattern")

    async def set_form_pattern(self, domain: str, url_pattern: str, pattern: dict) -> None:
        await self.set(
            self.make_key("form_pattern", domain, url_pattern),
            pattern,
            cache_type="form_pattern",
        )

    async def get_action_sequence(self, pattern_id: str) -> list | None:
        return await self.get(self.make_key("action_seq", pattern_id), "action_sequence")

    async def set_action_sequence(self, pattern_id: str, steps: list) -> None:
        await self.set(self.make_key("action_seq", pattern_id), steps, cache_type="action_sequence")

    async def get_llm_response(self, prompt: str, model: str) -> str | None:
        hit = await self.get(self.make_key("llm", model, prompt), "llm_response")
        if hit:
            # Roughly 1 token ~= 4 chars
            tokens_saved_total.labels(source="response_cache").inc(max(1, len(prompt) // 4))
        return hit

    async def set_llm_response(self, prompt: str, model: str, response: str, ttl: int = 86400) -> None:
        await self.set(self.make_key("llm", model, prompt), response, ttl=ttl, cache_type="llm_response")

    @staticmethod
    def serialize(obj: Any) -> str:
        return json.dumps(obj, default=str, sort_keys=True)
