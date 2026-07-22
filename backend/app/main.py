from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.database.init_db import init_db
from app.exceptions import register_exception_handlers
from app.middleware import RequestContextMiddleware
from app.api.routes.auth import router as auth_router
from app.api.routes.resume import router as resume_router
from app.api.routes.ats import router as ats_router
from app.api.routes.jobs import router as jobs_router
from app.api.routes.applications import router as applications_router
from app.api.routes.contacts import router as contacts_router
from app.api.routes.email import router as email_router
from app.api.routes.gmail import router as gmail_router
from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.settings import router as settings_router
from app.api.routes.health import router as health_router

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Refuse to serve production traffic with an insecure configuration (a
    # placeholder signing key, a wildcard CORS origin, SQL echo left on). This
    # raises rather than warns: a boot that looks healthy while every token on it
    # is forgeable is worse than a boot that fails loudly.
    settings.validate()

    # Schema management belongs to Alembic (`alembic upgrade head`). create_all is
    # kept for development and the test suite only: against an existing database
    # it silently skips tables that already exist, so it never applies a column or
    # index added by a later migration — it looks like schema management while
    # doing nothing, and leaves alembic_version unstamped on a fresh database.
    if settings.is_production:
        logger.info("skipping create_all; production schema is owned by Alembic")
    else:
        try:
            init_db()
            logger.info("database tables verified/created on startup")
        except Exception:
            # Still non-fatal in development, so the app can boot far enough to
            # serve /health and report *why* it is unhealthy instead of
            # crash-looping with the reason buried in a restart log.
            logger.exception("database initialization failed during startup")

    logger.info(
        "application started",
        extra={"environment": settings.ENVIRONMENT, "cors_origins": len(settings.CORS_ORIGINS)},
    )
    yield


app = FastAPI(
    title="Career API",
    description="Backend API for the Career SaaS platform.",
    version="1.0.0",
    lifespan=lifespan,
)

# Request id + timing.
#
# Note the ordering rule: add_middleware inserts at position 0, so the middleware
# added *last* ends up outermost. The runtime stack here is therefore
#   ServerErrorMiddleware -> CORSMiddleware -> RequestContextMiddleware -> router
# which means CORS preflights are answered before this middleware runs and are
# never timed or logged. That is fine, but it is the opposite of what the reading
# order of this file suggests.
app.add_middleware(RequestContextMiddleware)

# CORS: an explicit allowlist from CORS_ORIGINS. This was previously
# allow_origins=["*"] together with allow_credentials=True — a combination
# browsers reject outright, so credentialed cross-origin calls silently failed,
# and which would have been an open door for any origin if it had worked.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID", "X-Response-Time-ms"],
)

# Consistent error shape + a log record for every failure, including routes that
# have no try/except of their own.
register_exception_handlers(app)

# Health probes (unauthenticated, no prefix — probes hit /health directly).
app.include_router(health_router)

# Register the authentication router
app.include_router(auth_router, prefix="/api/auth", tags=["auth"])

# Register the resume management router
app.include_router(resume_router, prefix="/api/resume", tags=["resume"])

# Register the ATS compatibility router (Stage 6)
app.include_router(ats_router, prefix="/api/ats", tags=["ats"])

# Register the JD matching router (Stage 8)
app.include_router(jobs_router, prefix="/api/jobs", tags=["jobs"])

# Register the application tracker router (Stage 10)
app.include_router(applications_router, prefix="/api/applications", tags=["applications"])

# Register the contact management router (Stage 11)
app.include_router(contacts_router, prefix="/api/contacts", tags=["contacts"])

# Register the cold email campaign router (Stage 12)
app.include_router(email_router, prefix="/api/email", tags=["email"])

# Register the Gmail connection router (send cold email from the user's Gmail)
app.include_router(gmail_router, prefix="/api/gmail", tags=["gmail"])

# Register the dashboard aggregation router (Stage 13)
app.include_router(dashboard_router, prefix="/api/dashboard", tags=["dashboard"])

# Register the analytics router (Stage 14)
app.include_router(analytics_router, prefix="/api/analytics", tags=["analytics"])

# Register the settings & user preferences router (Stage 15)
app.include_router(settings_router, prefix="/api/settings", tags=["settings"])


@app.get("/")
def home():
    return {"message": "Career Backend Running"}
