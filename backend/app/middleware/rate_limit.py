"""In-process rate limiting for abuse-prone endpoints.

Used as a route dependency so each endpoint sets its own budget::

    @router.post("/login", dependencies=[Depends(RateLimiter(times=10, seconds=300))])

**Scope and limitations — read before relying on this.** State lives in this
process's memory. With multiple uvicorn workers or replicas, each holds its own
counters, so the effective limit is roughly ``limit x workers``. That is a real
weakening, but the alternative today is *no limit at all*, and a 5x-loosened
bound still turns unbounded OTP brute force into a bounded, slow, noisy attack.
Moving to a shared Redis backend is the correct fix when this runs on more than
one instance; the call sites would not change.

Counting is a fixed window, not a sliding one: a caller can spend their whole
budget at the end of one window and again at the start of the next, briefly
doubling the nominal rate. Accepted deliberately — it costs one integer per
key instead of a timestamp list, and the burst is small next to the brute-force
budget this exists to remove.
"""

from __future__ import annotations

import threading
import time

from fastapi import Depends, HTTPException, Request, status

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Trusted proxy hop count is not configurable yet; when deployed behind a single
# load balancer the client address is the first entry of X-Forwarded-For.
_FORWARDED_HEADER = "X-Forwarded-For"


def _client_key(request: Request) -> str:
    """Best-effort client identity.

    X-Forwarded-For is spoofable by a direct caller, so this is not an identity
    to make security decisions on — it only buckets counters. A determined
    attacker rotating the header defeats it; the honest floor here is that this
    stops casual and scripted abuse, not a distributed adversary.
    """
    forwarded = request.headers.get(_FORWARDED_HEADER, "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    client = request.client
    return client.host if client else "unknown"


class _FixedWindowCounter:
    """Thread-safe {key: (window_start, count)} store."""

    def __init__(self) -> None:
        self._counts: dict[str, tuple[float, int]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, window_seconds: int) -> int:
        """Records a request; returns the count within the current window."""
        now = time.monotonic()
        with self._lock:
            window_start, count = self._counts.get(key, (now, 0))
            if now - window_start >= window_seconds:
                window_start, count = now, 0
            count += 1
            self._counts[key] = (window_start, count)

            # Opportunistic sweep. Without it the dict grows one entry per unique
            # IP forever, which is a slow memory leak an attacker can drive.
            if len(self._counts) > 10_000:
                self._counts = {
                    k: (start, c)
                    for k, (start, c) in self._counts.items()
                    if now - start < window_seconds
                }
            return count

    def reset(self) -> None:
        with self._lock:
            self._counts.clear()


_counter = _FixedWindowCounter()


def reset_rate_limits() -> None:
    """Clears all counters. For tests — never call this from application code."""
    _counter.reset()


class RateLimiter:
    """Dependency enforcing ``times`` requests per ``seconds`` per client."""

    def __init__(self, times: int, seconds: int, *, scope: str | None = None) -> None:
        self.times = times
        self.seconds = seconds
        self.scope = scope

    async def __call__(self, request: Request) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return

        # Bucket per endpoint by default, so exhausting /login does not also lock
        # the caller out of /forgot-password.
        scope = self.scope or request.url.path
        key = f"{scope}:{_client_key(request)}"
        count = _counter.hit(key, self.seconds)

        if count > self.times:
            logger.warning(
                "rate limit exceeded",
                extra={"scope": scope, "path": request.url.path, "count": count},
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait a moment and try again.",
                headers={"Retry-After": str(self.seconds)},
            )


def rate_limit(times: int, seconds: int, *, scope: str | None = None):
    """Convenience wrapper: ``dependencies=[rate_limit(5, 60)]``."""
    return Depends(RateLimiter(times=times, seconds=seconds, scope=scope))
