"""Per-request correlation id and timing."""

from __future__ import annotations

import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.logging import get_logger, request_id_var

logger = get_logger("app.request")

# Header used to accept an upstream id (from a load balancer or the frontend) and
# to echo the effective one back, so a user-reported id can be grepped in logs.
REQUEST_ID_HEADER = "X-Request-ID"

# Paths that should not produce an access-log line. Health checks are polled every
# few seconds by probes and would otherwise dominate the logs.
_QUIET_PATHS = frozenset({"/health", "/health/live", "/health/ready", "/metrics"})


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Assigns each request an id, times it, and emits one access-log line.

    The id is published on :data:`request_id_var`, so any log record emitted while
    handling the request carries it automatically — including one written from a
    service several layers down that knows nothing about HTTP.
    """

    def __init__(self, app: ASGIApp, *, slow_request_ms: int = 1000) -> None:
        super().__init__(app)
        self._slow_request_ms = slow_request_ms

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get(REQUEST_ID_HEADER) or uuid.uuid4().hex[:12]
        token = request_id_var.set(request_id)
        # Also published on the request scope. The contextvar is convenient for
        # code that has no Request to hand (a service several layers down), but it
        # is reset when this middleware unwinds — and Starlette's
        # ServerErrorMiddleware, which runs the catch-all 500 handler, sits
        # *outside* this middleware. It would therefore see an empty id and the
        # one error response that most needs correlating would be the one without
        # a correlation id. The scope survives that boundary.
        request.state.request_id = request_id
        # perf_counter, not time(): this is a duration, and a wall-clock jump
        # (NTP correction) must not show up as a negative or absurd latency.
        started = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            # The exception handlers below produce the response body; this logs
            # the timing that would otherwise be lost, then re-raises so the
            # handler still runs.
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.exception(
                "request failed",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "duration_ms": round(elapsed_ms, 2),
                },
            )
            request_id_var.reset(token)
            raise

        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers[REQUEST_ID_HEADER] = request_id
        # Surfaces server-side duration in the browser's network tab, which makes
        # "the dashboard feels slow" diagnosable without reproducing it locally.
        response.headers["X-Response-Time-ms"] = f"{elapsed_ms:.2f}"

        if request.url.path not in _QUIET_PATHS:
            # Slow requests are the ones worth finding in a busy log, so they get
            # WARNING rather than being buried among the INFO lines.
            level = logger.warning if elapsed_ms >= self._slow_request_ms else logger.info
            level(
                "request",
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round(elapsed_ms, 2),
                },
            )

        request_id_var.reset(token)
        return response
