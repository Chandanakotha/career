"""Tests for Gmail-based cold email sending.

Covers the token cipher, the Gmail provider's non-raising send contract, the
connection status/route surface, and the "cold email must go through the user's
Gmail (never Resend)" gate in the campaign service.
"""

from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app.models.email_contact import EmailContact
from app.models.gmail_account import GmailAccount
from app.services.campaign_service import CampaignService
from app.services.email_template_service import EmailTemplateService
from app.services.providers.email_provider import (
    GmailEmailProvider,
    ResendEmailProvider,
    set_email_provider,
)
from app.services.resume_service import ResumeServiceError
from app.utils.crypto import decrypt_token, encrypt_token


class _FakeResponse:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


class TestTokenCipher:
    def test_roundtrip(self):
        assert decrypt_token(encrypt_token("ya29.a-secret")) == "ya29.a-secret"

    def test_tamper_is_rejected(self):
        token = encrypt_token("secret")
        raw = bytearray(base64.urlsafe_b64decode(token))
        raw[-1] ^= 0x01
        with pytest.raises(ValueError):
            decrypt_token(base64.urlsafe_b64encode(bytes(raw)).decode())


class TestGmailProvider:
    def test_send_success(self, monkeypatch):
        monkeypatch.setattr(
            httpx, "post", lambda *a, **k: _FakeResponse(200, {"id": "msg-123"})
        )
        result = GmailEmailProvider("tok", "me@gmail.com").send("to@example.com", "Hi", "<p>hi</p>")
        assert result.success
        assert "msg-123" in result.provider_response

    def test_send_failure_never_raises(self, monkeypatch):
        monkeypatch.setattr(
            httpx, "post", lambda *a, **k: _FakeResponse(401, text="unauthorized")
        )
        result = GmailEmailProvider("tok", "me@gmail.com").send("to@example.com", "Hi", "<p>hi</p>")
        assert not result.success
        assert "401" in result.error

    def test_network_error_never_raises(self, monkeypatch):
        def boom(*a, **k):
            raise httpx.ConnectError("down")

        monkeypatch.setattr(httpx, "post", boom)
        result = GmailEmailProvider("tok", "me@gmail.com").send("to@example.com", "Hi", "<p>hi</p>")
        assert not result.success

    def test_invalid_recipient(self):
        result = GmailEmailProvider("tok", "me@gmail.com").send("not-an-email", "s", "h")
        assert not result.success


class TestGmailRoutes:
    def test_status_unconnected(self, client, auth_headers):
        resp = client.get("/api/gmail/status", headers=auth_headers(email="g@example.com"))
        assert resp.status_code == 200
        body = resp.json()
        assert body["connected"] is False
        assert body["email"] is None

    def test_status_requires_auth(self, client):
        assert client.get("/api/gmail/status").status_code in (401, 403)

    def test_connect_requires_server_config(self, client, auth_headers):
        # GOOGLE_CLIENT_ID/SECRET are unset in the test env, so connecting is
        # unavailable (503) rather than producing a broken OAuth URL.
        resp = client.get("/api/gmail/connect", headers=auth_headers(email="g2@example.com"))
        assert resp.status_code == 503


class TestColdEmailGmailGate:
    def teardown_method(self):
        set_email_provider(None)  # restore the default (dev) provider

    def test_blocks_without_gmail_on_real_provider(self, db, make_user):
        # A real (Resend) provider must never send cold email: with no Gmail
        # connected the campaign is refused.
        set_email_provider(ResendEmailProvider("key", "from@example.com"))
        user = make_user(email="block@example.com")
        with pytest.raises(ResumeServiceError) as excinfo:
            CampaignService(db).dispatch_for(user.id)
        assert excinfo.value.status_code == 400
        assert "Gmail" in excinfo.value.detail

    def test_dev_provider_allowed_without_gmail(self, db, make_user):
        set_email_provider(None)  # dev mock in tests
        user = make_user(email="dev@example.com")
        dispatch = CampaignService(db).dispatch_for(user.id)
        assert dispatch.provider_name == "dev"

    def test_uses_gmail_when_connected(self, db, make_user):
        user = make_user(email="conn@example.com")
        db.add(
            GmailAccount(
                user_id=user.id,
                email_address="conn@gmail.com",
                access_token_enc=encrypt_token("live-token"),
                refresh_token_enc=None,
                token_expiry=datetime.now(timezone.utc) + timedelta(hours=1),
                scopes="",
            )
        )
        db.commit()
        dispatch = CampaignService(db).dispatch_for(user.id)
        assert dispatch.provider_name == "gmail"


class TestBulkSendLimit:
    def teardown_method(self):
        set_email_provider(None)

    def test_max_emails_caps_the_run(self, db, make_user):
        set_email_provider(None)  # dev provider sends successfully
        user = make_user(email="bulk@example.com")
        EmailTemplateService(db).save(user.id, "Hi {{name}}", "Body text", None)
        for i in range(5):
            db.add(EmailContact(user_id=user.id, name=f"N{i}", email=f"n{i}@example.com", status="Not Mailed"))
        db.commit()

        result = CampaignService(db).send_now(user.id, max_emails=2)
        assert result["queued"] == 2
        assert result["sent"] == 2
