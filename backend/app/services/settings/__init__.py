"""Settings module (Stage 15).

User-facing configuration for the account and for the other modules' behaviour.
It owns almost no storage of its own: each setting is kept wherever the module
that reads it already keeps its state, and this package is the one place that
knows how to reach them all.

  * profile / account / sessions      -> ``users`` columns
  * email campaign config             -> ``EmailCampaignConfig`` (Stage 12)
  * email signature                   -> ``EmailTemplate`` (Stage 12)
  * active resume                     -> ``Resume.is_active`` (Stage 4)
  * everything else (notifications,
    resume + application preferences) -> ``Setting`` (this stage)

Concerns are split across services deliberately — profile, security and
preferences change for different reasons and have different auth requirements.

Public surface:

  * :class:`~app.services.settings.settings_service.SettingsService`
    — the aggregate behind ``GET /api/settings``.
"""

from app.services.settings.settings_service import SettingsService

__all__ = ["SettingsService"]
