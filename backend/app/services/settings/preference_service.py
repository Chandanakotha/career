"""Preference Service (Stage 15).

The user's defaults for the other modules. Its main job is *routing writes to the
module that owns them* rather than keeping a second copy:

  * daily limit / send time / timezone -> :class:`SchedulerService` (Stage 12),
    which already validates them and is what the scheduler reads.
  * email signature                    -> :class:`EmailTemplateService`, which
    renders it into every outgoing email.
  * sender name                        -> ``EmailCampaignConfig.sender_name``,
    read by the campaign dispatch loop.
  * default active resume              -> :class:`ResumeService.set_active`,
    which owns the "exactly one active resume" rule.

Only the settings with no other owner (notifications aside — see
:mod:`notification_service` — plus resume display order, auto-ATS, and the
application defaults) are stored on the ``Setting`` row.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.campaign_repository import CampaignConfigRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.email_template_service import EmailTemplateService
from app.services.resume_service import ResumeService, ResumeServiceError
from app.services.scheduler_service import SchedulerService
from app.utils.application_status import STATUS_GROUPS, VALID_STATUSES

# Ordering options for the resume list (Stage 4 honours these).
RESUME_SORT_ORDERS = ("newest", "oldest", "name_az", "name_za")
# Ordering options the application tracker already supports (Stage 10).
APPLICATION_SORTS = (
    "newest", "oldest", "company_az", "company_za", "title_az", "score_desc", "score_asc",
)
# "All" plus the coarse status groups shown in the tracker's filter panel.
APPLICATION_FILTERS = ("All",) + tuple(STATUS_GROUPS.keys())

MAX_SENDER_NAME = 80


class PreferenceService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SettingsRepository(db)
        self.configs = CampaignConfigRepository(db)
        self.templates = EmailTemplateService(db)
        self.scheduler = SchedulerService(db)
        self.resumes = ResumeService(db)

    # ==================================================================
    # Read
    # ==================================================================
    def get(self, user_id: int) -> dict:
        row = self.repo.get_or_create(user_id)
        self.repo.commit()
        return {
            "resume": self._resume_block(user_id, row),
            "application": {
                "default_status": row.default_application_status,
                "default_sort": row.default_application_sort,
                "default_filter": row.default_application_filter,
                "status_options": sorted(VALID_STATUSES),
                "sort_options": list(APPLICATION_SORTS),
                "filter_options": list(APPLICATION_FILTERS),
            },
            "email_campaign": self._campaign_block(user_id),
        }

    def _resume_block(self, user_id: int, row) -> dict:
        active = self.resumes.repo.get_active(user_id)
        resumes = self.resumes.repo.list_for_user(user_id)
        return {
            "active_resume_id": active.id if active else None,
            "active_resume_name": active.resume_name if active else None,
            "auto_run_ats": row.auto_run_ats,
            "sort_order": row.resume_sort_order,
            "sort_options": list(RESUME_SORT_ORDERS),
            "available": [{"id": r.id, "name": r.resume_name} for r in resumes],
        }

    def _campaign_block(self, user_id: int) -> dict:
        config = self.configs.get_or_create(user_id)
        self.configs.commit()
        template = self.templates.get_or_empty(user_id)
        return {
            "daily_limit": config.daily_limit,
            "send_time": config.send_time,
            "timezone": config.timezone,
            "scheduler_enabled": config.scheduler_enabled,
            "paused": config.paused,
            "sender_name": config.sender_name,
            "signature": template["signature"],
        }

    # ==================================================================
    # Write — every field optional; only what is supplied is touched.
    # ==================================================================
    def update(
        self,
        user_id: int,
        *,
        # resume
        active_resume_id: Optional[int] = None,
        auto_run_ats: Optional[bool] = None,
        resume_sort_order: Optional[str] = None,
        # application
        default_application_status: Optional[str] = None,
        default_application_sort: Optional[str] = None,
        default_application_filter: Optional[str] = None,
        # email campaign
        daily_limit: Optional[int] = None,
        send_time: Optional[str] = None,
        timezone: Optional[str] = None,
        scheduler_enabled: Optional[bool] = None,
        sender_name: Optional[str] = None,
        signature: Optional[str] = None,
    ) -> dict:
        row = self.repo.get_or_create(user_id)

        # ----- Resume -----
        if active_resume_id is not None:
            # Reuses Stage 4's rule: activating one deactivates the rest.
            self.resumes.set_active(user_id, active_resume_id)
        if auto_run_ats is not None:
            row.auto_run_ats = bool(auto_run_ats)
        if resume_sort_order is not None:
            row.resume_sort_order = self._one_of(
                resume_sort_order, RESUME_SORT_ORDERS, "resume display order"
            )

        # ----- Application -----
        if default_application_status is not None:
            status = default_application_status.strip()
            if status not in VALID_STATUSES:
                raise ResumeServiceError(422, f"'{status}' is not a valid application status.")
            row.default_application_status = status
        if default_application_sort is not None:
            row.default_application_sort = self._one_of(
                default_application_sort, APPLICATION_SORTS, "application sort order"
            )
        if default_application_filter is not None:
            row.default_application_filter = self._one_of(
                default_application_filter, APPLICATION_FILTERS, "application filter"
            )

        self.repo.commit()

        # ----- Email campaign (delegated to the modules that own it) -----
        if any(v is not None for v in (daily_limit, send_time, timezone, scheduler_enabled)):
            self.scheduler.update_config(
                user_id,
                enabled=scheduler_enabled,
                send_time=send_time,
                timezone=timezone,
                daily_limit=daily_limit,
            )
        if sender_name is not None:
            config = self.configs.get_or_create(user_id)
            config.sender_name = sender_name.strip()[:MAX_SENDER_NAME] or None
            self.configs.commit()
        if signature is not None:
            self.templates.save_signature(user_id, signature)

        return self.get(user_id)

    @staticmethod
    def _one_of(value: str, allowed: tuple, label: str) -> str:
        cleaned = (value or "").strip()
        if cleaned not in allowed:
            raise ResumeServiceError(422, f"'{cleaned}' is not a valid {label}.")
        return cleaned

    # ==================================================================
    # Read helpers for the modules that consume these preferences.
    # ==================================================================
    def resume_sort_order(self, user_id: int) -> str:
        row = self.repo.get(user_id)
        return row.resume_sort_order if row else "newest"

    def application_defaults(self, user_id: int) -> dict:
        row = self.repo.get(user_id)
        if row is None:
            return {"status": "Applied", "sort": "newest", "filter": "All"}
        return {
            "status": row.default_application_status,
            "sort": row.default_application_sort,
            "filter": row.default_application_filter,
        }

    def auto_run_ats(self, user_id: int) -> bool:
        row = self.repo.get(user_id)
        return bool(row.auto_run_ats) if row else False
