"""
Monitoring Dashboard — Real-time System Metrics
================================================
Tracks API latency, error rates, memory usage, request counts.
Exposes /api/monitor endpoint for dashboard visualization.
"""

import time
import threading
from collections import deque
from datetime import datetime
from typing import Any, Dict, List


class MonitorDashboard:
    """Lightweight in-memory metrics collector."""

    def __init__(self, max_history: int = 500):
        self._max_history = max_history
        self._request_times: deque = deque(maxlen=max_history)
        self._error_counts: Dict[str, int] = {}
        self._endpoint_stats: Dict[str, Dict] = {}
        self._start_time = time.time()
        self._lock = threading.Lock()

    def record_request(self, endpoint: str, duration_ms: float, status_code: int = 200):
        """Record a completed request."""
        with self._lock:
            now = datetime.now().isoformat()
            self._request_times.append({
                "endpoint": endpoint,
                "duration_ms": round(duration_ms, 2),
                "status": status_code,
                "timestamp": now,
            })

            if endpoint not in self._endpoint_stats:
                self._endpoint_stats[endpoint] = {"count": 0, "errors": 0, "total_ms": 0}
            stats = self._endpoint_stats[endpoint]
            stats["count"] += 1
            stats["total_ms"] += duration_ms
            if status_code >= 400:
                stats["errors"] += 1
                self._error_counts[endpoint] = self._error_counts.get(endpoint, 0) + 1

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        with self._lock:
            durations = [r["duration_ms"] for r in self._request_times]
            avg_ms = sum(durations) / len(durations) if durations else 0
            p95_ms = sorted(durations)[int(len(durations) * 0.95)] if durations else 0
            p99_ms = sorted(durations)[int(len(durations) * 0.99)] if durations else 0
            total_requests = sum(s["count"] for s in self._endpoint_stats.values())
            total_errors = sum(s["errors"] for s in self._endpoint_stats.values())

            return {
                "uptime_seconds": round(time.time() - self._start_time, 0),
                "total_requests": total_requests,
                "total_errors": total_errors,
                "error_rate": round(total_errors / total_requests * 100, 2) if total_requests else 0,
                "avg_latency_ms": round(avg_ms, 2),
                "p95_latency_ms": round(p95_ms, 2),
                "p99_latency_ms": round(p99_ms, 2),
                "endpoints": {
                    ep: {
                        "count": s["count"],
                        "errors": s["errors"],
                        "avg_ms": round(s["total_ms"] / s["count"], 2) if s["count"] else 0,
                    }
                    for ep, s in self._endpoint_stats.items()
                },
                "recent_errors": [
                    r for r in list(self._request_times)[-50:]
                    if r["status"] >= 400
                ][-10:],
            }

    def get_latency_history(self, last_n: int = 60) -> List[Dict]:
        """Get recent latency data for charting."""
        with self._lock:
            return list(self._request_times)[-last_n:]


monitor_dashboard = MonitorDashboard()
