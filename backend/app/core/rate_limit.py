"""Sliding-window rate limiter with Redis support and in-memory fallback."""

import logging
import threading
import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import Request, status

from app.core.config import get_settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple fixed/sliding window rate limiter for sensitive endpoints."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        """Clear in-memory rate limit buckets (used by automated tests)."""
        with self._lock:
            self._buckets.clear()

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        """Enforce rate limit for the given key or raise AppError(429)."""
        if max_requests <= 0:
            return

        if self._check_redis(key, max_requests, window_seconds):
            return

        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            timestamps = self._buckets[key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if len(timestamps) >= max_requests:
                raise AppError(
                    detail="Rate limit exceeded. Please wait before trying again.",
                    code="rate_limit_exceeded",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                )
            timestamps.append(now)

    def _check_redis(self, key: str, max_requests: int, window_seconds: int) -> bool:
        """Attempt rate limiting via Redis when configured and reachable."""
        settings = get_settings()
        if settings.app_env.lower() in {"test", "testing"}:
            return False
        try:
            import redis

            client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.5)
            redis_key = f"ratelimit:{key}"
            raw_count = client.incr(redis_key)
            if not isinstance(raw_count, int):
                return False
            if raw_count == 1:
                client.expire(redis_key, window_seconds)
            if raw_count > max_requests:
                raise AppError(
                    detail="Rate limit exceeded. Please wait before trying again.",
                    code="rate_limit_exceeded",
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                )
            return True
        except AppError:
            raise
        except Exception:
            logger.debug("Redis unavailable for rate limiting; falling back to memory.")
            return False


rate_limiter = RateLimiter()


def enforce_rate_limit(scope: str, limit: int) -> Callable[[Request], None]:
    """Create a FastAPI dependency enforcing per-client IP rate limits."""

    def dependency(request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        rate_limiter.check(f"{scope}:{client_host}", max_requests=limit, window_seconds=60)

    return dependency
