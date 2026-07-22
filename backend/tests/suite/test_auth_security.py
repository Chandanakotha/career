"""Security regression tests for the auth surface.

The signup email-verification and OTP password-reset flows were removed (this app
sends no email): signup is instant and password reset is recovery-code based, so
those regression tests moved out with the endpoints. Recovery-code security is
covered in ``test_recovery.py``. What remains here is the production configuration
guard, which is unchanged except that it no longer requires an email provider.
"""

from __future__ import annotations

import pytest

from app.core.config import INSECURE_SECRET_KEYS, Settings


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
        for key, value in overrides.items():
            setattr(settings, key, value)
        return settings

    def test_valid_production_config_passes(self):
        self._prod_settings().validate()  # must not raise

    def test_production_needs_no_email_provider(self):
        """The app sends no email, so an unset provider must NOT block a prod boot."""
        self._prod_settings(EMAIL_PROVIDER="dev", RESEND_API_KEY="").validate()  # must not raise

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
