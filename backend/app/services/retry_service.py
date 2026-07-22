"""Retry Service (Stage 12).

Re-sends to contacts whose last attempt failed (all failed, or a selected subset).
Reuses the campaign run pipeline so retries are logged and status-updated exactly
like a normal send.
"""

from __future__ import annotations

from datetime import datetime
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.services.campaign_service import CampaignService
from app.services.email_queue_service import EmailQueueService
from app.services.resume_service import ResumeServiceError

_FAILED = "Failed"
_RETRY_CAP = 1000  # safety cap for a single retry run


class RetryService:
    def __init__(self, db: Session, now: Optional[Callable[[], datetime]] = None) -> None:
        self.db = db
        self.queue = EmailQueueService(db)
        self.campaigns = CampaignService(db, now=now)

    def retry(self, user_id: int, mode: str = "all", ids: list[int] | None = None) -> dict:
        self.campaigns.templates.require_valid(user_id)

        # Same Gmail-or-block rule as a normal send; resolved before we build a
        # campaign row so a missing Gmail connection fails cleanly.
        dispatch = self.campaigns.dispatch_for(user_id)

        if mode == "selected":
            if not ids:
                raise ResumeServiceError(400, "No contacts selected to retry.")
            contacts = self.queue.by_ids(user_id, ids, statuses=[_FAILED])
        else:  # all failed
            contacts = self.queue.eligible(user_id, [_FAILED], _RETRY_CAP)

        if not contacts:
            return {"campaign_id": None, "retried": 0, "sent": 0, "failed": 0,
                    "message": "No failed contacts to retry."}

        campaign = self.campaigns.campaigns.create(user_id, "retry")
        result = self.campaigns._run(user_id, campaign, contacts, dispatch=dispatch)
        return {"campaign_id": campaign.id, "retried": len(contacts), **result}
