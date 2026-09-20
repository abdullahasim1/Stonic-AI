"""
In-Memory TTL Cache for API Responses
Thread-safe cache with per-entry TTL, hit tracking, memory estimation,
and automatic background cleanup.
"""

import asyncio
import sys
import time
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Optional


@dataclass
class CachedResponse:
    """Single cached entry."""
    data: Any
    cached_at: float
    ttl: int
    hits: int = 0

    @property
    def expired(self) -> bool:
        return time.time() > self.cached_at + self.ttl


class APICache:
    """In-memory TTL cache with hit tracking and memory estimation."""

    def __init__(self, cleanup_interval: int = 60):
        self._cache: dict[str, CachedResponse] = {}
        self._lock = threading.Lock()
        self._cleanup_interval = cleanup_interval
        self._cleanup_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._start_cleanup()

    def _start_cleanup(self):
        def _loop():
            while not self._stop_event.wait(self._cleanup_interval):
                self.cleanup()
        t = threading.Thread(target=_loop, daemon=True)
        t.start()
        self._cleanup_thread = t

    def get(self, key: str) -> Optional[Any]:
        """Return cached data if not expired, else None."""
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            if entry.expired:
                del self._cache[key]
                return None
            entry.hits += 1
            return entry.data

    def set(self, key: str, data: Any, ttl: int = 300) -> None:
        """Store data with TTL (default 5 min)."""
        with self._lock:
            self._cache[key] = CachedResponse(
                data=data,
                cached_at=time.time(),
                ttl=ttl,
            )

    def invalidate(self, key: str) -> None:
        """Remove a specific key."""
        with self._lock:
            self._cache.pop(key, None)

    def clear(self) -> None:
        """Remove all cached entries."""
        with self._lock:
            self._cache.clear()

    async def get_or_set(self, key: str, fetch_fn: Callable, ttl: int = 300) -> Any:
        """Return cached data or call fetch_fn, cache, and return."""
        cached = self.get(key)
        if cached is not None:
            return cached
        result = await fetch_fn()
        self.set(key, result, ttl)
        return result

    def stats(self) -> dict:
        """Return {total_keys, total_hits, memory_estimate_bytes}."""
        with self._lock:
            total_hits = sum(e.hits for e in self._cache.values())
            # rough estimate: 50 bytes overhead per entry + sys.getsizeof per data
            mem = sum(50 + sys.getsizeof(e.data, 0) for e in self._cache.values())
            return {
                "total_keys": len(self._cache),
                "total_hits": total_hits,
                "memory_estimate_bytes": mem,
            }

    def cleanup(self) -> int:
        """Remove expired entries. Returns count removed."""
        removed = 0
        with self._lock:
            expired = [k for k, v in self._cache.items() if v.expired]
            for k in expired:
                del self._cache[k]
                removed += 1
        return removed

    def stop(self):
        """Stop background cleanup thread."""
        self._stop_event.set()


# Global singleton
api_cache = APICache()
