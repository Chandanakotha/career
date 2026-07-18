"""Structured application logging.

Call :func:`configure_logging` once at startup, then use :func:`get_logger` in
modules. Two output modes, chosen by ``LOG_JSON``:

* text (default, local) — ``12:01:02 INFO  auth  user signed up  user_id=4``
* JSON (production)     — one object per line, for an aggregator to parse.

Structured fields travel in the ``extra=`` dict rather than being interpolated
into the message, so a field stays queryable instead of dissolving into prose::

    logger.info("resume uploaded", extra={"user_id": 4, "resume_id": 9})

Request correlation is automatic: :data:`request_id_var` is set by
``RequestContextMiddleware`` and stamped onto every record emitted while handling
that request, so a stack trace can be tied back to the request that caused it.

Never log a credential. Anything whose key looks sensitive is redacted by
:class:`RedactionFilter`, but that filter is a backstop for mistakes — not a
licence to pass secrets and assume they get scrubbed.
"""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar
from typing import Any

from app.core.config import settings

# Correlation id for the in-flight request. Empty outside a request (startup,
# scheduler, CLI), which is why the formatters treat it as optional.
request_id_var: ContextVar[str] = ContextVar("request_id", default="")

# Attributes present on every LogRecord. Anything outside this set was supplied
# by the caller via extra= and is therefore a structured field worth emitting.
_STANDARD_ATTRS = frozenset({
    "args", "asctime", "created", "exc_info", "exc_text", "filename", "funcName",
    "levelname", "levelno", "lineno", "module", "msecs", "message", "msg", "name",
    "pathname", "process", "processName", "relativeCreated", "stack_info",
    "thread", "threadName", "taskName", "request_id",
})

# Substrings that mark a field as unloggable. Matched against the lowercased key.
_SENSITIVE_KEYS = (
    "password", "passwd", "secret", "token", "authorization", "api_key", "apikey",
    "otp", "code", "session", "cookie", "credential", "hashed",
)

_REDACTED = "[redacted]"


def _is_sensitive(key: str) -> bool:
    lowered = key.lower()
    return any(marker in lowered for marker in _SENSITIVE_KEYS)


class RedactionFilter(logging.Filter):
    """Blanks values whose field name looks like a credential.

    A backstop, not a guarantee: it can only see keys passed via ``extra=``. A
    secret interpolated into the message string itself is invisible here, so
    don't put one there.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in list(record.__dict__.items()):
            if key not in _STANDARD_ATTRS and _is_sensitive(key) and value is not None:
                record.__dict__[key] = _REDACTED
        return True


class RequestIdFilter(logging.Filter):
    """Stamps the current request id onto every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_var.get()
        return True


def _extra_fields(record: logging.LogRecord) -> dict[str, Any]:
    return {
        key: value
        for key, value in record.__dict__.items()
        if key not in _STANDARD_ATTRS and not key.startswith("_")
    }


class JsonFormatter(logging.Formatter):
    """One JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", "")
        if request_id:
            payload["request_id"] = request_id
        payload.update(_extra_fields(record))
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        # default=str so a stray datetime/UUID degrades to a string instead of
        # raising inside the logging call and losing the record entirely.
        return json.dumps(payload, default=str)


class TextFormatter(logging.Formatter):
    """Human-readable single line, with structured fields appended as k=v."""

    def __init__(self) -> None:
        super().__init__("%(asctime)s %(levelname)-7s %(name)s  %(message)s", "%H:%M:%S")

    def format(self, record: logging.LogRecord) -> str:
        base = super().format(record)
        request_id = getattr(record, "request_id", "")
        parts = [f"{k}={v}" for k, v in _extra_fields(record).items()]
        if request_id:
            parts.append(f"req={request_id}")
        if parts:
            base = f"{base}  {' '.join(parts)}"
        return base


def configure_logging() -> None:
    """Install handlers on the root logger. Idempotent."""
    root = logging.getLogger()

    # Replace existing handlers rather than adding to them, so repeated calls (or
    # uvicorn's own basicConfig) don't produce duplicate lines.
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if settings.LOG_JSON else TextFormatter())
    handler.addFilter(RequestIdFilter())
    handler.addFilter(RedactionFilter())

    level = getattr(logging, settings.LOG_LEVEL, logging.INFO)
    root.addHandler(handler)
    root.setLevel(level)

    # uvicorn installs its own handlers; let them propagate to ours instead so
    # access/error lines get the same formatting and request ids.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = []
        uvicorn_logger.propagate = True

    # SQLAlchemy's engine logger is controlled by SQL_ECHO on the engine itself;
    # keep it at WARNING so pool churn doesn't drown the app's own logs.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Returns a module logger. Use ``get_logger(__name__)``."""
    return logging.getLogger(name)
