"""Consistent API error responses.

Before Stage 16 there were zero exception handlers registered, so anything a
route didn't explicitly catch became a bare 500 with a traceback on stderr and no
log record tying it to a request.
"""

from __future__ import annotations

import logging
from unittest.mock import patch

import pytest

from app.services.resume_service import ResumeServiceError


class TestErrorShape:
    def test_404_uses_the_standard_shape(self, client):
        response = client.get("/api/does-not-exist")
        assert response.status_code == 404
        body = response.json()
        assert "detail" in body
        assert "request_id" in body

    def test_401_uses_the_standard_shape(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401
        assert "detail" in response.json()

    def test_error_request_id_matches_the_response_header(self, client):
        """The id in the body must be the one the user can quote from the header."""
        response = client.get("/api/auth/me")
        assert response.json()["request_id"] == response.headers["X-Request-ID"]

    def test_validation_error_is_flattened(self, client):
        # password missing entirely
        response = client.post("/api/auth/login", json={"email": "a@b.com"})
        assert response.status_code == 422
        body = response.json()
        assert "password" in body["detail"]
        assert isinstance(body["errors"], list)

    def test_validation_error_body_is_json_serialisable(self, client):
        """Pydantic v2 embeds the offending input and a ctx holding an exception
        object; both must be coerced or the handler itself 500s."""
        response = client.post(
            "/api/auth/signup",
            json={"full_name": "", "email": "x", "password": "short"},
        )
        assert response.status_code == 422
        assert response.json()["errors"]


class TestUnhandledExceptions:
    def test_unhandled_exception_returns_a_clean_500(self, client, auth_headers):
        headers = auth_headers()
        with patch(
            "app.services.dashboard_service.DashboardService.overview",
            side_effect=RuntimeError("kaboom"),
        ):
            response = client.get("/api/dashboard", headers=headers)

        assert response.status_code == 500
        body = response.json()
        assert "request_id" in body
        # The internal message must never reach the client.
        assert "kaboom" not in response.text

    def test_unhandled_exception_is_logged_with_the_traceback(self, client, auth_headers, caplog):
        """The dashboard routes had no try/except at all, so failures were silent."""
        headers = auth_headers()
        with caplog.at_level(logging.ERROR), patch(
            "app.services.dashboard_service.DashboardService.overview",
            side_effect=RuntimeError("kaboom"),
        ):
            client.get("/api/dashboard", headers=headers)

        assert "kaboom" in caplog.text  # traceback captured server-side
        assert any(r.levelno >= logging.ERROR for r in caplog.records)

    def test_domain_error_maps_to_its_status_code(self, client, auth_headers):
        headers = auth_headers()
        with patch(
            "app.services.dashboard_service.DashboardService.overview",
            side_effect=ResumeServiceError(404, "Nothing here."),
        ):
            response = client.get("/api/dashboard", headers=headers)

        assert response.status_code == 404
        assert response.json()["detail"] == "Nothing here."

    def test_client_domain_error_is_not_logged_as_an_error(self, client, auth_headers, caplog):
        """A 4xx is an expected outcome, not a defect. Logging it at ERROR would
        train everyone to ignore the error log."""
        headers = auth_headers()
        with caplog.at_level(logging.INFO), patch(
            "app.services.dashboard_service.DashboardService.overview",
            side_effect=ResumeServiceError(404, "Nothing here."),
        ):
            client.get("/api/dashboard", headers=headers)

        domain_records = [r for r in caplog.records if r.name == "app.errors"]
        assert domain_records
        assert all(r.levelno < logging.ERROR for r in domain_records)


class TestCors:
    def test_allowed_origin_is_reflected(self, client):
        response = client.get(
            "/health/live", headers={"Origin": "http://localhost:5173"}
        )
        assert response.headers["access-control-allow-origin"] == "http://localhost:5173"

    @pytest.mark.security
    def test_unknown_origin_is_not_allowed(self, client):
        """Previously allow_origins=["*"]; any site could have called the API."""
        response = client.get(
            "/health/live", headers={"Origin": "https://evil.example.com"}
        )
        assert response.headers.get("access-control-allow-origin") != "https://evil.example.com"
        assert response.headers.get("access-control-allow-origin") != "*"
