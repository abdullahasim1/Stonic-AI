"""
Centralized error handling for Jarvis AI services.
Structured error reporting, retry logic, and circuit breaker pattern.
"""

import time
import logging
import functools
import traceback
from datetime import datetime
from typing import Any, Callable, Dict, Optional

logger = logging.getLogger("jarvis.error_handler")


class ServiceError(Exception):
    """Structured service error with component and severity tracking."""

    def __init__(self, component: str, message: str, severity: str = "error", details: Optional[Dict] = None):
        self.component = component
        self.message = message
        self.severity = severity
        self.details = details or {}
        super().__init__(f"[{component}] {message}")


class CircuitOpenError(ServiceError):
    """Raised when a circuit breaker is open."""
    pass


class ErrorHandler:
    """Catches, logs, and tracks service errors. Retry + circuit breaker utilities."""

    def __init__(self, max_recent: int = 100):
        self._error_counts: Dict[str, int] = {}
        self._recent_errors: list = []
        self._max_recent = max_recent
        self._circuit_states: Dict[str, Dict] = {}

    def handle(self, component: str, error: Exception, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle an error, return standardized error dict."""
        if isinstance(error, ServiceError):
            severity = error.severity
            details = {**error.details, **(context or {})}
            component = error.component
            message = error.message
        else:
            severity = "error"
            details = dict(context) if context else {}
            message = str(error)

        self._error_counts[component] = self._error_counts.get(component, 0) + 1

        error_dict = {
            "success": False,
            "error": message,
            "component": component,
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
        }

        self._recent_errors.append(error_dict)
        if len(self._recent_errors) > self._max_recent:
            self._recent_errors = self._recent_errors[-self._max_recent:]

        log_fn = logger.warning if severity == "warning" else logger.error
        log_fn(f"[{component}] {message}")
        return error_dict

    def retry(self, fn=None, *, max_retries: int = 3, backoff: float = 1.0, component: str = "unknown"):
        """Decorator that retries a callable on failure with exponential backoff."""
        def decorator(func):
            import asyncio
            if asyncio.iscoroutinefunction(func):
                @functools.wraps(func)
                async def async_wrapper(*args, **kwargs):
                    last_error = None
                    for attempt in range(max_retries + 1):
                        try:
                            return await func(*args, **kwargs)
                        except Exception as e:
                            last_error = e
                            if attempt < max_retries:
                                wait = backoff * (2 ** attempt)
                                logger.info(f"[{component}] Retry {attempt+1}/{max_retries} after {wait}s")
                                await asyncio.sleep(wait)
                    self.handle(component, last_error)
                    raise last_error
                return async_wrapper
            else:
                @functools.wraps(func)
                def sync_wrapper(*args, **kwargs):
                    last_error = None
                    for attempt in range(max_retries + 1):
                        try:
                            return func(*args, **kwargs)
                        except Exception as e:
                            last_error = e
                            if attempt < max_retries:
                                wait = backoff * (2 ** attempt)
                                logger.info(f"[{component}] Retry {attempt+1}/{max_retries} after {wait}s")
                                time.sleep(wait)
                    self.handle(component, last_error)
                    raise last_error
                return sync_wrapper

        if fn is not None:
            return decorator(fn)
        return decorator

    def circuit_breaker(self, failure_threshold: int = 5, recovery_timeout: float = 60.0):
        """Decorator that blocks calls to a failing service after threshold."""
        def decorator(func):
            state = {"failures": 0, "open_since": None}

            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                if state["open_since"] is not None:
                    elapsed = time.time() - state["open_since"]
                    if elapsed < recovery_timeout:
                        raise CircuitOpenError(
                            component=func.__name__,
                            message=f"Circuit open for {recovery_timeout - elapsed:.0f}s more",
                            severity="warning",
                        )
                    state["open_since"] = None
                    state["failures"] = 0
                    logger.info(f"[{func.__name__}] Circuit half-open, retrying")

                try:
                    result = func(*args, **kwargs)
                    state["failures"] = 0
                    return result
                except CircuitOpenError:
                    raise
                except Exception as e:
                    state["failures"] += 1
                    if state["failures"] >= failure_threshold:
                        state["open_since"] = time.time()
                        logger.warning(f"[{func.__name__}] Circuit opened after {failure_threshold} failures")
                    raise

            wrapper._circuit_state = state
            return wrapper
        return decorator

    def get_error_stats(self) -> Dict[str, Any]:
        """Return error counts per component and recent errors."""
        return {
            "error_counts": dict(self._error_counts),
            "recent_errors": list(self._recent_errors),
        }


error_handler = ErrorHandler()
