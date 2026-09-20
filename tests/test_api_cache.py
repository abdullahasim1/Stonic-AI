"""Tests for in-memory TTL API cache."""
import sys
import os
import time
import asyncio
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.api_cache import CachedResponse, APICache, api_cache


class TestCachedResponse:

    def test_expired_true(self):
        r = CachedResponse(data="x", cached_at=time.time() - 100, ttl=10)
        assert r.expired is True

    def test_expired_false(self):
        r = CachedResponse(data="x", cached_at=time.time(), ttl=60)
        assert r.expired is False


class TestAPICache:

    def setup_method(self):
        self.cache = APICache.__new__(APICache)
        self.cache._cache = {}
        import threading
        self.cache._lock = threading.Lock()
        self.cache._cleanup_interval = 9999
        self.cache._stop_event = threading.Event()
        self.cache._cleanup_thread = None

    def test_set_and_get(self):
        self.cache.set("k1", {"msg": "hello"}, ttl=30)
        assert self.cache.get("k1") == {"msg": "hello"}

    def test_expired_returns_none(self):
        self.cache.set("k2", "value", ttl=0)
        time.sleep(0.05)
        assert self.cache.get("k2") is None

    def test_invalidate(self):
        self.cache.set("k3", "data")
        self.cache.invalidate("k3")
        assert self.cache.get("k3") is None

    def test_clear(self):
        self.cache.set("a", 1)
        self.cache.set("b", 2)
        self.cache.clear()
        assert self.cache.get("a") is None
        assert self.cache.get("b") is None

    def test_get_or_set_caches(self):
        call_count = 0

        async def fetch():
            nonlocal call_count
            call_count += 1
            return "fresh"

        result = asyncio.run(self.cache.get_or_set("gos1", fetch, ttl=60))
        assert result == "fresh"
        assert call_count == 1
        # second call should use cache
        result2 = asyncio.run(self.cache.get_or_set("gos1", fetch, ttl=60))
        assert result2 == "fresh"
        assert call_count == 1

    def test_get_or_set_returns_cached(self):
        self.cache.set("gos2", "cached_val")
        call_count = 0

        async def fetch():
            nonlocal call_count
            call_count += 1
            return "new_val"

        result = asyncio.run(self.cache.get_or_set("gos2", fetch))
        assert result == "cached_val"
        assert call_count == 0

    def test_stats(self):
        self.cache.set("s1", "a")
        self.cache.set("s2", "b")
        self.cache.get("s1")  # hit
        self.cache.get("s1")  # hit
        self.cache.get("missing")  # miss (not stored)
        stats = self.cache.stats()
        assert stats["total_keys"] == 2
        assert stats["total_hits"] == 2
        assert stats["memory_estimate_bytes"] > 0

    def test_cleanup_removes_expired(self):
        self.cache.set("c1", "gone", ttl=0)
        self.cache.set("c2", "stay", ttl=300)
        time.sleep(0.05)
        removed = self.cache.cleanup()
        assert removed == 1
        assert self.cache.get("c1") is None
        assert self.cache.get("c2") == "stay"
