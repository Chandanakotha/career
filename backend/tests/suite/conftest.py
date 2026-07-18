"""Shared fixtures for the pytest suite.

Import order matters here and is not negotiable. ``app.core.config`` evaluates
its settings as class attributes at import time, and ``app.database.session``
builds the engine at import time from those settings. So the environment must be
set, and the engine swapped, *before* anything imports ``app.main`` — otherwise
the suite quietly points at whatever DATABASE_URL the developer's .env holds,
which is the production Supabase instance.
"""

from __future__ import annotations

import os
import tempfile

# --- must run before any `app.*` import -------------------------------------
_TMP_UPLOADS = tempfile.mkdtemp(prefix="career_pytest_uploads_")
os.environ["UPLOAD_DIR"] = _TMP_UPLOADS
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["ENVIRONMENT"] = "development"
os.environ["STORAGE_BACKEND"] = "local"
os.environ["SECRET_KEY"] = "test-secret-key-not-used-in-any-real-deployment-0123456789"
os.environ["RESEND_API_KEY"] = ""  # forces the mock email provider
os.environ["SQL_ECHO"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "true"
# ----------------------------------------------------------------------------

import pytest  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.database.session as session_mod  # noqa: E402

_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
session_mod.engine = _engine
session_mod.SessionLocal = _TestingSession

import app.database.base  # noqa: E402,F401  (registers every model on Base)
from app.database.session import Base  # noqa: E402
from app.api import dependencies as deps  # noqa: E402

deps.SessionLocal = _TestingSession

import app.services.storage as storage_mod  # noqa: E402
storage_mod._backend = None  # rebuild against the temp UPLOAD_DIR

from starlette.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.middleware import reset_rate_limits  # noqa: E402
from app.models.user import User  # noqa: E402
from app.utils.security import hash_password  # noqa: E402
from tests.suite.constants import TEST_PASSWORD  # noqa: E402

__all__ = ["TEST_PASSWORD"]


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    Base.metadata.create_all(bind=_engine)
    yield
    Base.metadata.drop_all(bind=_engine)


@pytest.fixture(autouse=True)
def _clean_state():
    """Truncate every table and clear rate-limit counters between tests.

    Rate-limit state is process-global and keyed by client address, which is a
    constant ("testclient") for every test. Without this reset, tests would leak
    counters into each other and fail in whatever order happened to exhaust a
    budget first — a genuinely miserable class of flake.
    """
    reset_rate_limits()
    yield
    reset_rate_limits()
    with _engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.exec_driver_sql(f'DELETE FROM "{table.name}"')


@pytest.fixture
def db():
    session = _TestingSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    # raise_server_exceptions=False so the registered exception handlers produce a
    # real 500 response, exactly as they would in production. The default re-raises
    # into the test instead, which would make the handlers untestable.
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def make_user(db):
    """Factory for persisted users. ``make_user(email=..., is_verified=False)``."""

    def _make(
        email: str = "user@example.com",
        password: str = TEST_PASSWORD,
        *,
        full_name: str = "Test User",
        is_verified: bool = True,
        is_active: bool = True,
        otp_code: str | None = None,
        otp_expiry=None,
        otp_attempts: int = 0,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email,
            hashed_password=hash_password(password),
            is_verified=is_verified,
            is_active=is_active,
            otp_code=otp_code,
            otp_expiry=otp_expiry,
            otp_attempts=otp_attempts,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    return _make


@pytest.fixture
def auth_headers(client, make_user):
    """Bearer headers for a freshly created, verified user."""

    def _headers(email: str = "user@example.com") -> dict[str, str]:
        make_user(email=email)
        response = client.post(
            "/api/auth/login", json={"email": email, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _headers
