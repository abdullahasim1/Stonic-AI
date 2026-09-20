"""Tests for centralized error handling module."""
import sys
import os
import time
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.error_handler import (
    ServiceError,
    CircuitOpenError,
    ErrorHandler,
    error_handler,
)


class TestErrorHandler:

    def test_handle_returns_error_dict(self):
        eh = ErrorHandler()
        result = eh.handle("test", ValueError("boom"))
        assert result["success"] is False
        assert result["error"] == "boom"
        assert result["component"] == "test"
        assert result["severity"] == "error"
        assert "T" in result["timestamp"]

    def test_handle_service_error_preserves_fields(self):
        eh = ErrorHandler()
        err = ServiceError("auth", "token expired", severity="warning")
        result = eh.handle("ignored", err)
        assert result["component"] == "auth"
        assert result["severity"] == "warning"

    def test_retry_success_after_fail(self):
        eh = ErrorHandler()
        call_count = 0

        @eh.retry(max_retries=3, backoff=0.01, component="retry_test")
        def flaky():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("transient")
            return "ok"

        assert flaky() == "ok"
        assert call_count == 2

    def test_retry_exhausted(self):
        eh = ErrorHandler()

        @eh.retry(max_retries=2, backoff=0.01, component="fail_test")
        def always_fails():
            raise RuntimeError("permanent")

        with pytest.raises(RuntimeError, match="permanent"):
            always_fails()

    def test_circuit_breaker_opens(self):
        eh = ErrorHandler()

        @eh.circuit_breaker(failure_threshold=3, recovery_timeout=10)
        def failing():
            raise ValueError("down")

        for _ in range(3):
            try:
                failing()
            except ValueError:
                pass

        with pytest.raises(CircuitOpenError):
            failing()

    def test_circuit_breaker_resets(self):
        eh = ErrorHandler()
        call_count = [0]

        @eh.circuit_breaker(failure_threshold=2, recovery_timeout=0.1)
        def flaky():
            call_count[0] += 1
            if call_count[0] <= 2:
                raise ValueError("down")
            return "up"

        for _ in range(2):
            try:
                flaky()
            except ValueError:
                pass

        with pytest.raises(CircuitOpenError):
            flaky()

        time.sleep(0.15)
        assert flaky() == "up"

    def test_get_error_stats(self):
        eh = ErrorHandler()
        eh.handle("comp_a", Exception("e1"))
        eh.handle("comp_b", Exception("e2"))
        eh.handle("comp_a", Exception("e3"))
        stats = eh.get_error_stats()
        assert stats["error_counts"]["comp_a"] == 2
        assert stats["error_counts"]["comp_b"] == 1
        assert len(stats["recent_errors"]) == 3
