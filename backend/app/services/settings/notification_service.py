"""Notification preferences (Stage 15).

Stores which notifications the user wants. Distinct from the Stage 13
``app.services.notification_service``, which *derives* dashboard notifications
from the user's data — that one decides what there is to say, this one decides
whether the user wants to hear it.

Each preference maps to a real notification channel; a toggle is only offered
here if something actually reads it, so the switches are never decorative:

  * ``email_verification``    -> the OTP mails sent on signup / email change
  * ``ats_complete``          -> the Stage 13 dashboard's ATS notifications
  * ``jd_match``              -> JD match notifications
  * ``campaign``              -> cold-email campaign notifications
  * ``application_reminders`` -> stale-application reminders
  * ``product_updates``       -> the product announcement item
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.settings_repository import SettingsRepository

# Public key -> Setting column. The API speaks the short keys.
NOTIFICATION_KEYS = {
    "email_verification": "notify_email_verification",
    "ats_complete": "notify_ats_complete",
    "jd_match": "notify_jd_match",
    "campaign": "notify_campaign",
    "application_reminders": "notify_application_reminders",
    "product_updates": "notify_product_updates",
}

# Human-readable copy for the settings UI, kept beside the keys it describes.
NOTIFICATION_LABELS = {
    "email_verification": (
        "Email verification",
        "Security codes when you sign up or change your email address.",
    ),
    "ats_complete": ("ATS completion", "When an ATS analysis of your resume finishes."),
    "jd_match": ("JD matches", "When a job description is matched against your resume."),
    "campaign": ("Cold email campaigns", "Campaign results, failures and retries."),
    "application_reminders": (
        "Application reminders",
        "Nudges about applications that have been waiting a while.",
    ),
    "product_updates": ("Product updates", "New features and announcements."),
}


class NotificationSettingsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SettingsRepository(db)

    def get(self, user_id: int) -> dict:
        row = self.repo.get_or_create(user_id)
        self.repo.commit()
        return {
            "preferences": {key: getattr(row, column) for key, column in NOTIFICATION_KEYS.items()},
            "options": [
                {"key": key, "label": NOTIFICATION_LABELS[key][0],
                 "description": NOTIFICATION_LABELS[key][1]}
                for key in NOTIFICATION_KEYS
            ],
        }

    def update(self, user_id: int, preferences: Optional[dict] = None) -> dict:
        """Set only the toggles present in ``preferences``; ignore unknown keys."""
        row = self.repo.get_or_create(user_id)
        for key, value in (preferences or {}).items():
            column = NOTIFICATION_KEYS.get(key)
            if column is not None and value is not None:
                setattr(row, column, bool(value))
        self.repo.commit()
        self.repo.refresh(row)
        return self.get(user_id)

    def is_enabled(self, user_id: int, key: str) -> bool:
        """Whether a given notification channel is on. Defaults to on."""
        column = NOTIFICATION_KEYS.get(key)
        if column is None:
            return True
        row = self.repo.get(user_id)
        return bool(getattr(row, column)) if row else True
