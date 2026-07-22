"""Tests for the email-free recovery-code password reset flow.

Signup issues a one-time recovery code; /recovery/verify exchanges it for a
short-lived reset token; /recovery/reset sets a new password and rotates the
code. No email is ever sent.
"""

from __future__ import annotations

import pytest

from app.utils.security import hash_recovery_code
from tests.suite.constants import TEST_PASSWORD

NEW_PASSWORD = "brand-new-pass-123"


def _signup(client, email="rec@example.com"):
    resp = client.post(
        "/api/auth/signup",
        json={"full_name": "Rec User", "email": email, "password": TEST_PASSWORD},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestSignupRecoveryCode:
    def test_signup_returns_a_recovery_code(self, client):
        body = _signup(client)
        assert body.get("recovery_code")
        assert len(body["recovery_code"].replace("-", "")) >= 12

    def test_two_signups_get_different_codes(self, client):
        a = _signup(client, "a@example.com")["recovery_code"]
        b = _signup(client, "b@example.com")["recovery_code"]
        assert a != b


class TestRecoveryFlow:
    def test_full_flow_resets_password_and_rotates_code(self, client):
        body = _signup(client, "flow@example.com")
        code, email = body["recovery_code"], body["email"]

        verify = client.post(
            "/api/auth/recovery/verify", json={"email": email, "recovery_code": code}
        )
        assert verify.status_code == 200, verify.text
        token = verify.json()["reset_token"]

        reset = client.post(
            "/api/auth/recovery/reset", json={"reset_token": token, "new_password": NEW_PASSWORD}
        )
        assert reset.status_code == 200, reset.text
        new_code = reset.json()["recovery_code"]
        assert new_code and new_code != code

        # New password logs in (reset also verifies the account); old one does not.
        assert client.post(
            "/api/auth/login", json={"email": email, "password": NEW_PASSWORD}
        ).status_code == 200
        assert client.post(
            "/api/auth/login", json={"email": email, "password": TEST_PASSWORD}
        ).status_code == 401

        # The used recovery code is dead; the rotated one works.
        assert client.post(
            "/api/auth/recovery/verify", json={"email": email, "recovery_code": code}
        ).status_code == 400
        assert client.post(
            "/api/auth/recovery/verify", json={"email": email, "recovery_code": new_code}
        ).status_code == 200

    def test_code_is_case_and_dash_insensitive(self, client):
        body = _signup(client, "case@example.com")
        messy = body["recovery_code"].lower().replace("-", "")
        verify = client.post(
            "/api/auth/recovery/verify", json={"email": body["email"], "recovery_code": messy}
        )
        assert verify.status_code == 200, verify.text

    def test_wrong_code_is_generic_error(self, client):
        body = _signup(client, "wrong@example.com")
        verify = client.post(
            "/api/auth/recovery/verify",
            json={"email": body["email"], "recovery_code": "ZZZZ-ZZZZ-ZZZZ-ZZZZ"},
        )
        assert verify.status_code == 400
        assert "Invalid email or recovery code" in verify.json()["detail"]

    def test_unknown_email_gives_same_generic_error(self, client):
        # No enumeration: unknown email and wrong code must be indistinguishable.
        verify = client.post(
            "/api/auth/recovery/verify",
            json={"email": "nobody@example.com", "recovery_code": "ABCD-EFGH-JKMN-PQRS"},
        )
        assert verify.status_code == 400
        assert "Invalid email or recovery code" in verify.json()["detail"]

    def test_reset_rejects_garbage_token(self, client):
        reset = client.post(
            "/api/auth/recovery/reset", json={"reset_token": "not-a-token", "new_password": NEW_PASSWORD}
        )
        assert reset.status_code == 400

    def test_ordinary_access_token_cannot_reset(self, client):
        """A normal login token lacks the recovery purpose claim, so it must not
        be replayable against /recovery/reset."""
        body = _signup(client, "replay@example.com")
        token = client.post(
            "/api/auth/recovery/verify",
            json={"email": body["email"], "recovery_code": body["recovery_code"]},
        ).json()["reset_token"]
        client.post(
            "/api/auth/recovery/reset", json={"reset_token": token, "new_password": NEW_PASSWORD}
        )
        access = client.post(
            "/api/auth/login", json={"email": body["email"], "password": NEW_PASSWORD}
        ).json()["access_token"]

        reset = client.post(
            "/api/auth/recovery/reset", json={"reset_token": access, "new_password": "yet-another-1"}
        )
        assert reset.status_code == 400

    def test_deactivated_account_cannot_recover(self, client, db, make_user):
        user = make_user(email="off@example.com", is_active=False)
        user.recovery_code_hash = hash_recovery_code("ABCD-EFGH-JKMN-PQRS")
        db.commit()
        verify = client.post(
            "/api/auth/recovery/verify",
            json={"email": "off@example.com", "recovery_code": "ABCD-EFGH-JKMN-PQRS"},
        )
        assert verify.status_code == 403


class TestRegenerate:
    def test_requires_authentication(self, client):
        assert client.post("/api/auth/recovery/regenerate").status_code in (401, 403)

    def test_regenerate_enables_recovery_for_existing_user(self, client, auth_headers):
        # Users created without a code (predating the feature) can obtain one.
        headers = auth_headers(email="regen@example.com")
        resp = client.post("/api/auth/recovery/regenerate", headers=headers)
        assert resp.status_code == 200, resp.text
        code = resp.json()["recovery_code"]

        verify = client.post(
            "/api/auth/recovery/verify", json={"email": "regen@example.com", "recovery_code": code}
        )
        assert verify.status_code == 200, verify.text
