"""Settings Service (Stage 15) — aggregation & orchestration.

The single entry point behind ``GET /api/settings``. Like the Stage 13 dashboard
and the Stage 14 analytics service, it owns no rules of its own: it composes what
the focused services expose so the settings page loads in one call instead of
seven.

  * profile / photo / email change -> :class:`ProfileService`
  * password + sessions            -> :class:`SecurityService`
  * module preferences             -> :class:`PreferenceService`
  * notification toggles           -> :class:`NotificationSettingsService`
  * data export                    -> :class:`DataExportService`
  * deletion                       -> :class:`AccountDeletionService`
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings as app_config
from app.models.user import User
from app.services.settings.account_deletion_service import AccountDeletionService
from app.services.settings.data_export_service import DataExportService
from app.services.settings.notification_service import NotificationSettingsService
from app.services.settings.preference_service import PreferenceService
from app.services.settings.profile_service import ProfileService
from app.services.settings.security_service import SecurityService

APP_VERSION = "1.0.0"
BACKEND_VERSION = "1.0.0"
SUPPORT_EMAIL = "support@careersaas.app"
PRIVACY_POLICY_URL = "/help#privacy"
TERMS_URL = "/help#terms"


class SettingsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.profile = ProfileService(db)
        self.security = SecurityService(db)
        self.preferences = PreferenceService(db)
        self.notifications = NotificationSettingsService(db)
        self.exporter = DataExportService(db)
        self.deletion = AccountDeletionService(db)

    def overview(self, user: User, token_payload: Optional[dict] = None) -> dict:
        """Everything the settings page needs, in one call."""
        return {
            "profile": self.profile.get(user),
            "account": self._account(user),
            "security": self.security.overview(user, token_payload),
            "preferences": self.preferences.get(user.id),
            "notifications": self.notifications.get(user.id),
            "data": self.deletion.preview(user.id),
            "about": self.about(),
        }

    def _account(self, user: User) -> dict:
        return {
            "email": user.email,
            "pending_email": user.pending_email,
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }

    def about(self) -> dict:
        return {
            "app_version": APP_VERSION,
            "backend_version": BACKEND_VERSION,
            "database_status": self._database_status(),
            "support_email": SUPPORT_EMAIL,
            "privacy_policy_url": PRIVACY_POLICY_URL,
            "terms_url": TERMS_URL,
            "email_provider": app_config.EMAIL_PROVIDER,
            "storage_backend": app_config.STORAGE_BACKEND,
            # Every dependency is permissively licensed; the list lives with the
            # lockfiles rather than being duplicated (and going stale) here.
            "licenses_url": "/help#licenses",
        }

    def _database_status(self) -> dict:
        """Live connectivity check — reported, never raised."""
        from sqlalchemy import text
        try:
            self.db.execute(text("SELECT 1"))
            return {"connected": True, "message": "Connected"}
        except Exception as exc:  # noqa: BLE001 - status must never 500 the page
            return {"connected": False, "message": f"Unavailable: {type(exc).__name__}"}
