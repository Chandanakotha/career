"""Scheduler Service (Stage 12).

Owns the per-user schedule configuration and decides when a scheduled run is due.
Enforces **one scheduled run per day** via ``last_run_date``. The actual trigger
(:meth:`run_if_due`) is meant to be called by a cron/worker; it delegates the
sending to :class:`CampaignService`.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.repositories.campaign_repository import CampaignConfigRepository
from app.services.campaign_service import CampaignService
from app.services.resume_service import ResumeServiceError

_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")


class SchedulerService:
    def __init__(self, db: Session, now: Optional[Callable[[], datetime]] = None) -> None:
        self.db = db
        self.repo = CampaignConfigRepository(db)
        self._now = now or datetime.utcnow

    def get_config(self, user_id: int) -> dict:
        config = self.repo.get_or_create(user_id)
        self.repo.commit()
        return self._out(config)

    def update_config(self, user_id: int, enabled: bool | None = None,
                      send_time: str | None = None, timezone: str | None = None,
                      daily_limit: int | None = None) -> dict:
        config = self.repo.get_or_create(user_id)
        if enabled is not None:
            config.scheduler_enabled = bool(enabled)
        if send_time is not None:
            if not _TIME_RE.match(send_time.strip()):
                raise ResumeServiceError(422, "Send time must be in HH:MM 24-hour format.")
            config.send_time = send_time.strip()
        if timezone is not None and timezone.strip():
            config.timezone = timezone.strip()
        if daily_limit is not None:
            if daily_limit < 1 or daily_limit > 1000:
                raise ResumeServiceError(422, "Daily limit must be between 1 and 1000.")
            config.daily_limit = int(daily_limit)
        self.repo.commit()
        self.repo.refresh(config)
        return self._out(config)

    # ------------------------------------------------------------------
    def is_due(self, user_id: int, now: datetime | None = None) -> bool:
        now = now or self._now()
        config = self.repo.get(user_id)
        if config is None or not config.scheduler_enabled or config.paused:
            return False
        if config.last_run_date == now.date():
            return False  # already ran today
        current = f"{now.hour:02d}:{now.minute:02d}"
        return current >= config.send_time

    def run_if_due(self, user_id: int, now: datetime | None = None) -> dict:
        """Run a scheduled send if due; records the run date so it runs once/day."""
        now = now or self._now()
        if not self.is_due(user_id, now):
            return {"ran": False, "reason": "not_due"}
        campaign_service = CampaignService(self.db, now=lambda: now)
        result = campaign_service.send_now(user_id, trigger="scheduled")
        config = self.repo.get_or_create(user_id)
        config.last_run_date = now.date()
        self.repo.commit()
        return {"ran": True, **result}

    def _out(self, config) -> dict:
        return {
            "scheduler_enabled": config.scheduler_enabled,
            "send_time": config.send_time,
            "timezone": config.timezone,
            "daily_limit": config.daily_limit,
            "last_run_date": config.last_run_date.isoformat() if config.last_run_date else None,
            "paused": config.paused,
        }
