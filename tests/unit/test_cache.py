"""In-memory LRU + key generation tests."""
import pytest

from src.services.cache import CacheService


def test_make_key_deterministic():
    a = CacheService.make_key("form", "linkedin.com", "abc")
    b = CacheService.make_key("form", "linkedin.com", "abc")
    assert a == b


def test_make_key_differs_by_input():
    a = CacheService.make_key("form", "linkedin.com", "abc")
    b = CacheService.make_key("form", "linkedin.com", "xyz")
    assert a != b


@pytest.mark.asyncio
async def test_memory_lru_eviction():
    svc = CacheService()
    svc._memory.maxsize = 3
    for i in range(5):
        svc._memory.set(f"k{i}", i)
    assert svc._memory.get("k0") is None
    assert svc._memory.get("k4") == 4
