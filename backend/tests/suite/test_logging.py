"""Structured logging, redaction, and the OTP-in-logs fix."""

from __future__ import annotations

import json
import logging

import pytest

from app.core.logging import (
    JsonFormatter,
    RedactionFilter,
    TextFormatter,
    request_id_var,
)
from app.services.email import EmailService


def _record(**extra) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname=__file__, lineno=1,
        msg="hello", args=(), exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


class TestJsonFormatter:
    def test_emits_one_json_object(self):
        payload = json.loads(JsonFormatter().format(_record(user_id=7)))
        assert payload["message"] == "hello"
        assert payload["level"] == "INFO"
        assert payload["user_id"] == 7

    def test_includes_request_id_when_set(self):
        token = request_id_var.set("abc123")
        try:
            record = _record()
            record.request_id = request_id_var.get()
            payload = json.loads(JsonFormatter().format(record))
        finally:
            request_id_var.reset(token)
        assert payload["request_id"] == "abc123"

    def test_non_serialisable_values_do_not_break_logging(self):
        """A stray object must degrade to a string, not raise inside logging.

        An exception thrown by the formatter loses the record entirely — the
        worst possible failure mode for the thing you debug outages with.
        """
        from datetime import datetime

        payload = json.loads(JsonFormatter().format(_record(when=datetime(2026, 1, 1))))
        assert "2026-01-01" in payload["when"]


class TestTextFormatter:
    def test_appends_structured_fields(self):
        line = TextFormatter().format(_record(user_id=7, action="upload"))
        assert "hello" in line
        assert "user_id=7" in line
        assert "action=upload" in line


@pytest.mark.security
class TestRedaction:
    @pytest.mark.parametrize(
        "field",
        ["password", "hashed_password", "secret_key", "access_token", "api_key",
         "otp_code", "authorization", "session_id", "cookie"],
    )
    def test_sensitive_fields_are_redacted(self, field):
        record = _record(**{field: "super-sensitive-value"})
        RedactionFilter().filter(record)
        assert getattr(record, field) == "[redacted]"

    def test_ordinary_fields_survive(self):
        record = _record(user_id=7, path="/api/resume", duration_ms=12.5)
        RedactionFilter().filter(record)
        assert record.user_id == 7
        assert record.path == "/api/resume"

    def test_redaction_applies_through_the_formatter(self):
        record = _record(password="hunter2")
        RedactionFilter().filter(record)
        assert "hunter2" not in JsonFormatter().format(record)


@pytest.mark.security
class TestOtpIsNotLoggedInProduction:
    """The OTP console echo previously ran unconditionally, before the provider
    check, so every real password-reset code was written to stdout next to the
    address it belonged to."""

    def test_production_never_echoes_the_otp(self, monkeypatch, capsys):
        from app.core.config import settings

        monkeypatch.setattr(settings, "ENVIRONMENT", "production")
        EmailService.send_otp_email("victim@example.com", "654321")
        EmailService.send_password_reset_email("victim@example.com", "112233")

        output = capsys.readouterr().out
        assert "654321" not in output
        assert "112233" not in output
        assert "victim@example.com" not in output

    def test_development_still_echoes_the_otp(self, monkeypatch, capsys):
        """Local development must stay usable without an email provider."""
        from app.core.config import settings

        monkeypatch.setattr(settings, "ENVIRONMENT", "development")
        EmailService.send_otp_email("dev@example.com", "654321")

        assert "654321" in capsys.readouterr().out

    def test_email_failure_is_reported_not_raised(self, monkeypatch, caplog):
        """Delivery is best-effort: a provider outage must not take signup down."""
        from app.core.config import settings

        monkeypatch.setattr(settings, "ENVIRONMENT", "development")
        monkeypatch.setattr(settings, "RESEND_API_KEY", "re_a_real_looking_key")
        monkeypatch.setattr(
            "app.services.email.resend.Emails.send",
            lambda *a, **k: (_ for _ in ()).throw(RuntimeError("provider down")),
        )

        with caplog.at_level(logging.ERROR):
            assert EmailService.send_otp_email("user@example.com", "111111") is False
        assert "email dispatch failed" in caplog.text


class TestRequestContext:
    def test_response_carries_request_id_and_timing(self, client):
        response = client.get("/health/live")
        assert response.headers["X-Request-ID"]
        assert float(response.headers["X-Response-Time-ms"]) >= 0

    def test_supplied_request_id_is_honoured(self, client):
        response = client.get("/health/live", headers={"X-Request-ID": "trace-me-123"})
        assert response.headers["X-Request-ID"] == "trace-me-123"

    def test_each_request_gets_a_distinct_id(self, client):
        first = client.get("/health/live").headers["X-Request-ID"]
        second = client.get("/health/live").headers["X-Request-ID"]
        assert first != second

    def test_access_log_line_carries_method_status_and_duration(self, client, caplog):
        with caplog.at_level(logging.INFO, logger="app.request"):
            client.get("/api/auth/me")

        record = next(r for r in caplog.records if r.name == "app.request")
        assert record.method == "GET"
        assert record.path == "/api/auth/me"
        assert record.status == 401
        assert record.duration_ms >= 0
