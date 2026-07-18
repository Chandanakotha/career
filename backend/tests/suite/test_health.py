"""Health and readiness probe behaviour."""

from __future__ import annotations

from unittest.mock import patch

import pytest


class TestLiveness:
    def test_liveness_is_ok(self, client):
        response = client.get("/health/live")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_liveness_needs_no_auth(self, client):
        # A probe has no credentials. If this ever 401s, orchestrators will
        # conclude the process is dead and restart it forever.
        assert "authorization" not in {k.lower() for k in client.headers}
        assert client.get("/health/live").status_code == 200


class TestReadiness:
    def test_ready_when_database_is_up(self, client):
        response = client.get("/health/ready")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ready"
        assert body["database"]["status"] == "up"

    def test_returns_503_when_database_is_down(self, client):
        """The whole point: a broken DB must take the instance out of rotation.

        Before this endpoint existed the only probe was `GET /`, a hardcoded
        string that returned 200 with the database completely gone.
        """
        with patch(
            "app.api.routes.health._check_database",
            return_value={"status": "down", "error": "OperationalError"},
        ):
            response = client.get("/health/ready")

        assert response.status_code == 503
        assert response.json()["status"] == "not_ready"


class TestHealth:
    def test_reports_every_dependency(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "healthy"
        assert set(body["checks"]) == {"database", "storage", "email"}
        assert body["environment"] == "development"
        assert body["uptime_seconds"] >= 0

    def test_storage_check_detects_unwritable_directory(self, client):
        with patch(
            "app.api.routes.health._check_storage",
            return_value={"status": "down", "backend": "local", "error": "PermissionError"},
        ):
            response = client.get("/health")

        assert response.status_code == 503
        assert response.json()["status"] == "unhealthy"

    def test_unconfigured_email_is_degraded_not_unhealthy(self, client):
        """Email being unconfigured must not fail the health check.

        Every non-mail feature still works; failing the probe would pull the whole
        site out of rotation over a missing API key.
        """
        with patch(
            "app.api.routes.health._check_email",
            return_value={"status": "degraded", "provider": "resend"},
        ):
            response = client.get("/health")

        assert response.status_code == 200
        assert response.json()["status"] == "degraded"

    def test_dev_email_provider_is_healthy_in_development(self, client):
        from app.api.routes.health import _check_email

        assert _check_email()["status"] == "up"

    def test_dev_email_provider_is_degraded_in_production(self, monkeypatch):
        """Mocked mail is the point locally; in production it means no user can
        ever verify an address or reset a password, while every send reports
        success. That must not read as healthy."""
        from app.api.routes.health import _check_email
        from app.core.config import settings

        monkeypatch.setattr(settings, "ENVIRONMENT", "production")
        monkeypatch.setattr(settings, "EMAIL_PROVIDER", "dev")

        assert _check_email()["status"] == "degraded"

    @pytest.mark.security
    def test_health_never_leaks_internals(self, client):
        """Unauthenticated endpoint: status only, no connection strings or secrets."""
        with patch(
            "app.api.routes.health._check_database",
            side_effect=None,
            return_value={"status": "down", "error": "OperationalError"},
        ):
            body = client.get("/health").text.lower()

        for leak in ("password", "postgresql://", "postgresql+psycopg", "secret", "@db."):
            assert leak not in body

    def test_health_is_excluded_from_access_logs(self, client, caplog):
        """Probes poll every few seconds; logging them would drown real traffic."""
        import logging

        with caplog.at_level(logging.INFO, logger="app.request"):
            client.get("/health/live")
            client.get("/api/auth/me")  # a non-quiet path, for contrast

        logged_paths = [
            getattr(record, "path", None)
            for record in caplog.records
            if record.name == "app.request"
        ]
        assert "/health/live" not in logged_paths
        assert "/api/auth/me" in logged_paths
