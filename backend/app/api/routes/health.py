"""Health and readiness probes.

Three endpoints, because orchestrators need to distinguish two different
questions and a human needs a third:

* ``/health/live``  — is the process alive? Never touches a dependency, so a
  database blip cannot get the container killed and restarted pointlessly.
* ``/health/ready`` — can this instance serve traffic? Checks the database, and
  returns 503 when it cannot, so a load balancer takes it out of rotation.
* ``/health``       — full dependency report for humans and dashboards.

All are unauthenticated: a probe has no credentials. They therefore report
*status only* — never a connection string, credential, or exception message that
would tell an anonymous caller about our internals.
"""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

_STARTED_AT = time.time()


def _check_database(db: Session) -> dict:
    started = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - a probe reports, it never raises
        # The exception type is safe to expose; its message could carry the host
        # or credentials, so it goes to the log and not to the response.
        logger.error("health: database unreachable", extra={"error": type(exc).__name__})
        return {"status": "down", "error": type(exc).__name__}
    return {
        "status": "up",
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
    }


def _check_storage() -> dict:
    if settings.STORAGE_BACKEND != "local":
        # Nothing to probe locally; the remote bucket is exercised on real use.
        return {"status": "up", "backend": settings.STORAGE_BACKEND}

    root = Path(settings.UPLOAD_DIR)
    try:
        root.mkdir(parents=True, exist_ok=True)
        # Writability is the property that actually matters — an existing but
        # read-only directory passes an exists() check and still fails every
        # upload. Probe it directly and clean up.
        probe = root / ".health_check"
        probe.write_bytes(b"ok")
        probe.unlink()
    except OSError as exc:
        logger.error("health: storage not writable", extra={"error": type(exc).__name__})
        return {"status": "down", "backend": "local", "error": type(exc).__name__}
    return {"status": "up", "backend": "local"}


def _check_email() -> dict:
    # Configuration check only. Sending a probe email on every poll would be
    # expensive, rate-limited, and would mail somebody.
    provider = settings.EMAIL_PROVIDER
    if provider == "dev":
        # Healthy locally, where mocking mail is the point. In production it means
        # OTP delivery is silently a no-op, which breaks signup and password reset
        # while every send still reports success — so report it rather than let it
        # look fine. (Settings.validate() refuses this boot outright; this covers
        # the case where the provider is unset after startup.)
        return {
            "status": "degraded" if settings.is_production else "up",
            "provider": "dev",
            "note": "mock sender; no mail is delivered",
        }
    configured = bool(settings.RESEND_API_KEY.strip())
    return {"status": "up" if configured else "degraded", "provider": provider}


@router.get("/health/live", tags=["health"])
def liveness() -> dict:
    """Liveness probe. 200 whenever the process can serve a request."""
    return {"status": "ok"}


@router.get("/health/ready", tags=["health"])
def readiness(response: Response, db: Session = Depends(get_db)) -> dict:
    """Readiness probe. 503 when the database is unreachable."""
    database = _check_database(db)
    ready = database["status"] == "up"
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ready" if ready else "not_ready", "database": database}


@router.get("/health", tags=["health"])
def health(response: Response, db: Session = Depends(get_db)) -> dict:
    """Full dependency report.

    503 if a hard dependency is down. Email being unconfigured is "degraded", not
    "down" — the app still serves every non-mail feature, and failing the whole
    health check for it would take the site out of rotation over a missing key.
    """
    checks = {
        "database": _check_database(db),
        "storage": _check_storage(),
        "email": _check_email(),
    }

    if any(check["status"] == "down" for check in checks.values()):
        overall = "unhealthy"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif any(check["status"] == "degraded" for check in checks.values()):
        overall = "degraded"
    else:
        overall = "healthy"

    return {
        "status": overall,
        "environment": settings.ENVIRONMENT,
        "uptime_seconds": round(time.time() - _STARTED_AT, 1),
        "checks": checks,
    }
