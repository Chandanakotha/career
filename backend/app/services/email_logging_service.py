"""Logging Service (Stage 12).

Records every send attempt as an :class:`EmailLog` and exposes campaign history +
logs for the UI. Keeps persistence of logs/history separate from campaign logic.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models.email_campaign import Campaign, EmailLog
from app.models.email_contact import EmailContact
from app.repositories.campaign_repository import CampaignRepository, EmailLogRepository
from app.services.providers.email_provider import SendResult


class EmailLoggingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.logs = EmailLogRepository(db)
        self.campaigns = CampaignRepository(db)

    def record(self, user_id: int, campaign_id: int, contact: EmailContact, result: SendResult) -> EmailLog:
        return self.logs.create(
            user_id=user_id,
            campaign_id=campaign_id,
            contact_id=contact.id,
            recipient=contact.email,
            status="sent" if result.success else "failed",
            failure_reason=None if result.success else (result.error or "Unknown error"),
            provider_response=result.provider_response,
        )

    def sent_today(self, user_id: int, day: date) -> int:
        return self.logs.sent_count_on(user_id, day)

    # ------------------------------------------------------------------
    def list_logs(self, user_id: int, status: str | None, page: int, page_size: int) -> dict:
        rows, total = self.logs.list(user_id, status, None, page, page_size)
        return {
            "total": total, "page": max(1, page), "page_size": page_size,
            "logs": [self._log_out(r) for r in rows],
        }

    def list_history(self, user_id: int, page: int, page_size: int) -> dict:
        rows, total = self.campaigns.history(user_id, page, page_size)
        return {
            "total": total, "page": max(1, page), "page_size": page_size,
            "campaigns": [self._campaign_out(c) for c in rows],
        }

    def _log_out(self, log: EmailLog) -> dict:
        return {
            "id": log.id,
            "campaign_id": log.campaign_id,
            "recipient": log.recipient,
            "status": log.status,
            "failure_reason": log.failure_reason,
            "provider_response": log.provider_response,
            "sent_at": log.sent_at.isoformat() if log.sent_at else None,
        }

    def _campaign_out(self, c: Campaign) -> dict:
        return {
            "id": c.id,
            "trigger": c.trigger,
            "status": c.status,
            "attempted": c.attempted,
            "sent": c.sent,
            "failed": c.failed,
            "duration_seconds": c.duration_seconds,
            "started_at": c.started_at.isoformat() if c.started_at else None,
            "finished_at": c.finished_at.isoformat() if c.finished_at else None,
        }
