"""Regression tests for the authentication vulnerabilities fixed in Stage 16.

Each test here maps to a specific defect that was live in the code. They are
written to fail loudly if the old behaviour ever returns, so please don't relax
one to make a refactor pass — the assertion *is* the security property.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.api.routes.auth import generate_otp
from app.core.config import INSECURE_SECRET_KEYS, Settings
from tests.suite.constants import TEST_PASSWORD


def _future() -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=10)


# ---------------------------------------------------------------------------
# The account takeover: /verify-email minted a token for any verified account
# without ever checking the OTP.
# ---------------------------------------------------------------------------
@pytest.mark.security
class TestVerifyEmailBypass:
    def test_wrong_otp_on_verified_account_issues_no_token(self, client, make_user):
        """The exact exploit: wrong code + known email used to return a session."""
        make_user(email="victim@example.com", is_verified=True, otp_code="111111")

        response = client.post(
            "/api/auth/verify-email",
            json={"email": "victim@example.com", "code": "000000"},
        )

        assert response.status_code == 400
        assert "access_token" not in response.json()

    def test_correct_otp_on_verified_account_still_issues_no_token(self, client, make_user):
        """Even the *right* code must not authenticate an already-verified account.

        Otherwise the OTP quietly becomes a permanent second password: it is
        emailed in cleartext and never rotates after verification.
        """
        make_user(email="victim@example.com", is_verified=True, otp_code="111111")

        response = client.post(
            "/api/auth/verify-email",
            json={"email": "victim@example.com", "code": "111111"},
        )

        assert response.status_code == 400
        assert "access_token" not in response.json()

    def test_unverified_user_with_correct_otp_is_verified_and_gets_token(self, client, make_user):
        """The legitimate flow must still work — this is what signup depends on."""
        make_user(
            email="new@example.com",
            is_verified=False,
            otp_code="123456",
            otp_expiry=_future(),
        )

        response = client.post(
            "/api/auth/verify-email",
            json={"email": "new@example.com", "code": "123456"},
        )

        assert response.status_code == 200
        token = response.json()["access_token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "new@example.com"
        assert me.json()["is_verified"] is True

    def test_unverified_user_with_wrong_otp_gets_no_token(self, client, make_user):
        make_user(
            email="new@example.com",
            is_verified=False,
            otp_code="123456",
            otp_expiry=_future(),
        )

        response = client.post(
            "/api/auth/verify-email",
            json={"email": "new@example.com", "code": "999999"},
        )

        assert response.status_code == 400
        assert "access_token" not in response.json()

    def test_deactivated_account_cannot_verify(self, client, make_user):
        make_user(
            email="banned@example.com",
            is_verified=False,
            is_active=False,
            otp_code="123456",
            otp_expiry=_future(),
        )

        response = client.post(
            "/api/auth/verify-email",
            json={"email": "banned@example.com", "code": "123456"},
        )

        assert response.status_code == 403
        assert "access_token" not in response.json()


# ---------------------------------------------------------------------------
# Password reset
# ---------------------------------------------------------------------------
@pytest.mark.security
class TestPasswordReset:
    def test_reset_revokes_existing_sessions(self, client, make_user, db):
        """A reset must kill tokens minted before it.

        A user resets *because* they think they're compromised. If the attacker's
        bearer token keeps working afterwards, the reset accomplished nothing.
        """
        make_user(email="victim@example.com", otp_code="123456", otp_expiry=_future())

        login = client.post(
            "/api/auth/login",
            json={"email": "victim@example.com", "password": TEST_PASSWORD},
        )
        stolen_token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {stolen_token}"}
        assert client.get("/api/auth/me", headers=headers).status_code == 200

        reset = client.post(
            "/api/auth/reset-password",
            json={
                "email": "victim@example.com",
                "otp_code": "123456",
                "new_password": "a-brand-new-password",
            },
        )
        assert reset.status_code == 200

        # The pre-reset token must now be dead.
        assert client.get("/api/auth/me", headers=headers).status_code == 401

    def test_reset_rejects_deactivated_account(self, client, make_user):
        """Reset also sets is_verified, so it must not revive a disabled account."""
        make_user(
            email="banned@example.com",
            is_active=False,
            otp_code="123456",
            otp_expiry=_future(),
        )

        response = client.post(
            "/api/auth/reset-password",
            json={
                "email": "banned@example.com",
                "otp_code": "123456",
                "new_password": "a-brand-new-password",
            },
        )

        assert response.status_code == 403

    def test_reset_with_wrong_otp_leaves_password_unchanged(self, client, make_user):
        make_user(email="user@example.com", otp_code="123456", otp_expiry=_future())

        response = client.post(
            "/api/auth/reset-password",
            json={
                "email": "user@example.com",
                "otp_code": "999999",
                "new_password": "attacker-chosen",
            },
        )
        assert response.status_code == 400

        # Original password still works; the attacker's choice does not.
        assert client.post(
            "/api/auth/login",
            json={"email": "user@example.com", "password": TEST_PASSWORD},
        ).status_code == 200
        assert client.post(
            "/api/auth/login",
            json={"email": "user@example.com", "password": "attacker-chosen"},
        ).status_code == 401

    def test_expired_otp_is_rejected(self, client, make_user):
        make_user(
            email="user@example.com",
            otp_code="123456",
            otp_expiry=datetime.now(timezone.utc) - timedelta(minutes=1),
        )

        response = client.post(
            "/api/auth/reset-password",
            json={
                "email": "user@example.com",
                "otp_code": "123456",
                "new_password": "a-brand-new-password",
            },
        )

        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# OTP generation
# ---------------------------------------------------------------------------
@pytest.mark.security
class TestOtpGeneration:
    def test_otp_is_always_six_digits(self):
        for _ in range(200):
            code = generate_otp()
            assert len(code) == 6
            assert code.isdigit()

    def test_otp_uses_the_full_code_space(self):
        """randbelow(1_000_000) with zero-padding, not randint(100000, 999999).

        The old generator could never emit a leading zero, throwing away 10% of
        the space for free. This asserts the padded range is reachable rather
        than asserting on a specific value, which would be flaky by construction.
        """
        codes = {generate_otp() for _ in range(3000)}
        assert any(code.startswith("0") for code in codes), (
            "no leading-zero code in 3000 draws — generator likely excludes them"
        )
        # Sanity: a working CSPRNG should not be repeating itself here.
        assert len(codes) > 2500


# ---------------------------------------------------------------------------
# Configuration guard
# ---------------------------------------------------------------------------
@pytest.mark.security
class TestConfigGuard:
    def _prod_settings(self, **overrides) -> Settings:
        settings = Settings()
        settings.ENVIRONMENT = "production"
        settings.SECRET_KEY = "a" * 64
        settings.DATABASE_URL = "postgresql+psycopg://user:pass@host:5432/db"
        settings.CORS_ORIGINS = ["https://app.example.com"]
        settings.SQL_ECHO = False
        settings.EMAIL_PROVIDER = "resend"
        settings.RESEND_API_KEY = "re_a_real_looking_key"
        for key, value in overrides.items():
            setattr(settings, key, value)
        return settings

    def test_valid_production_config_passes(self):
        self._prod_settings().validate()  # must not raise

    @pytest.mark.parametrize("placeholder", sorted(INSECURE_SECRET_KEYS))
    def test_placeholder_secret_key_refuses_to_boot(self, placeholder):
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            self._prod_settings(SECRET_KEY=placeholder).validate()

    def test_short_secret_key_refuses_to_boot(self):
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            self._prod_settings(SECRET_KEY="short").validate()

    def test_wildcard_cors_refuses_to_boot(self):
        with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
            self._prod_settings(CORS_ORIGINS=["*"]).validate()

    def test_sql_echo_refuses_to_boot(self):
        with pytest.raises(RuntimeError, match="SQL_ECHO"):
            self._prod_settings(SQL_ECHO=True).validate()

    def test_unconfigured_email_refuses_to_boot(self):
        """The mock provider reports success while delivering nothing, so booting
        production with it silently breaks signup verification and reset."""
        with pytest.raises(RuntimeError, match="Email provider"):
            self._prod_settings(EMAIL_PROVIDER="dev", RESEND_API_KEY="").validate()

    def test_missing_database_url_refuses_to_boot(self):
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            self._prod_settings(DATABASE_URL="").validate()

    def test_all_problems_are_reported_together(self):
        """One boot, one list. Fixing them one restart at a time is miserable."""
        with pytest.raises(RuntimeError) as exc_info:
            self._prod_settings(
                SECRET_KEY="change_this_later",
                CORS_ORIGINS=["*"],
                SQL_ECHO=True,
            ).validate()

        message = str(exc_info.value)
        assert "SECRET_KEY" in message
        assert "CORS_ORIGINS" in message
        assert "SQL_ECHO" in message

    def test_development_is_not_validated(self):
        """Local dev must stay frictionless — the guard is production-only."""
        settings = self._prod_settings(SECRET_KEY="change_this_later")
        settings.ENVIRONMENT = "development"
        settings.validate()  # must not raise
