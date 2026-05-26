"""Thin Anthropic Claude client with response caching."""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.config import settings
from src.services.cache import CacheService
from src.services.model_selector import estimate_complexity, select_model
from src.utils.logging import get_logger
from src.utils.metrics import tokens_used_total

if TYPE_CHECKING:
    from anthropic import AsyncAnthropic

logger = get_logger(__name__)


class ClaudeClient:
    def __init__(self, cache: CacheService | None = None) -> None:
        self.cache = cache or CacheService()
        self._client: "AsyncAnthropic | None" = None

    def _get_client(self) -> "AsyncAnthropic":
        if self._client is None:
            from anthropic import AsyncAnthropic

            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    async def complete(
        self,
        prompt: str,
        *,
        system: str | None = None,
        complexity: str = "medium",
        max_tokens: int = 1024,
        use_cache: bool = True,
    ) -> str:
        model = select_model(complexity)
        cache_key = f"{system or ''}\n---\n{prompt}"
        if use_cache and settings.enable_response_cache:
            cached = await self.cache.get_llm_response(cache_key, model)
            if cached is not None:
                logger.debug("llm_cache_hit", model=model)
                return cached

        if not settings.anthropic_api_key:
            # Deterministic offline stub: useful for tests/dev without API key
            stub = f"[stub:{model}] {prompt[:200]}"
            await self.cache.set_llm_response(cache_key, model, stub)
            return stub

        client = self._get_client()
        msg = await client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system or "",
            messages=[{"role": "user", "content": prompt}],
        )
        text = "".join(block.text for block in msg.content if getattr(block, "type", "") == "text")
        tokens = getattr(msg.usage, "input_tokens", 0) + getattr(msg.usage, "output_tokens", 0)
        tokens_used_total.labels(model=model).inc(tokens)

        if use_cache and settings.enable_response_cache:
            await self.cache.set_llm_response(cache_key, model, text)
        return text

    async def auto_complete(
        self, prompt: str, *, output_kind: str = "text", **kwargs
    ) -> str:
        return await self.complete(
            prompt, complexity=estimate_complexity(prompt, output_kind), **kwargs
        )
