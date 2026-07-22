"""Campaign Service (Stage 12) — orchestration.

Runs a campaign: builds the eligible queue (respecting the daily limit), renders
the template per contact, dispatches via the provider, logs every attempt, updates
each contact's status (Mailed / Failed) and records campaign history. Also owns
pause / resume / stop control and "clear all marks".

Sending is provider-agnostic and non-raising, so one bad recipient never aborts a
run. The loop re-checks control state between sends, so a background worker can
honour pause/stop mid-run; for small daily batches it simply runs to completion.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Callable, Optional

from sqlalchemy.orm import Session

from app.models.email_campaign import Campaign
from app.repositories.campaign_repository import (
    CampaignConfigRepository,
    CampaignRepository,
)
from app.repositories.contact_repository import ContactRepository
from app.repositories.gmail_account_repository import GmailAccountRepository
from app.services.email_dispatch_service import EmailDispatchService
from app.services.email_logging_service import EmailLoggingService
from app.services.email_queue_service import EmailQueueService
from app.services.email_template_service import EmailTemplateService
from app.services.gmail_oauth_service import GmailOAuthService
from app.services.providers.email_provider import GmailEmailProvider, get_email_provider
from app.services.resume_service import ResumeServiceError
from app.utils.contact_status import DEFAULT_STATUS


class CampaignService:
    def __init__(self, db: Session, now: Optional[Callable[[], datetime]] = None) -> None:
        self.db = db
        self.templates = EmailTemplateService(db)
        self.dispatch = EmailDispatchService()
        self.queue = EmailQueueService(db)
        self.logging = EmailLoggingService(db)
        self.config_repo = CampaignConfigRepository(db)
        self.campaigns = CampaignRepository(db)
        self.contacts = ContactRepository(db)
        self._now = now or datetime.utcnow

    # ------------------------------------------------------------------
    # Sending
    # ------------------------------------------------------------------
    def _remaining_today(self, user_id: int, daily_limit: int) -> int:
        sent_today = self.logging.sent_today(user_id, self._now().date())
        return max(0, daily_limit - sent_today)

    def dispatch_for(self, user_id: int) -> EmailDispatchService:
        """Return the dispatch that sends as this user.

        Cold email goes out through the user's own connected Gmail account, never
        through Resend. If Gmail is not connected we allow only the dev mock (so
        local development and the test suite still run) — any real provider is
        refused with a "connect your Gmail" error, honouring the rule that Resend
        is never used for cold email.
        """
        account = GmailAccountRepository(self.db).get_by_user(user_id)
        if account is not None:
            access_token = GmailOAuthService(self.db).get_valid_access_token(account)
            return EmailDispatchService(provider=GmailEmailProvider(access_token, account.email_address))

        fallback = get_email_provider()
        if fallback.name == "dev":
            return EmailDispatchService(provider=fallback)
        raise ResumeServiceError(400, "Connect your Gmail account before sending cold emails.")

    def send_now(self, user_id: int, trigger: str = "send_now", max_emails: int | None = None) -> dict:
        """Send to eligible Not-Mailed contacts.

        Capped by the remaining daily limit and, if given, ``max_emails`` (the
        "number of emails to send" chosen on the bulk-send screen).
        """
        self.templates.require_valid(user_id)
        config = self.config_repo.get_or_create(user_id)
        if config.paused:
            raise ResumeServiceError(409, "Sending is paused. Resume before sending.")

        # Resolve the per-user Gmail dispatch first: this raises before a campaign
        # row is created if Gmail is not connected, so no empty campaign is logged.
        dispatch = self.dispatch_for(user_id)

        limit = self._remaining_today(user_id, config.daily_limit)
        if max_emails is not None:
            limit = min(limit, max(0, max_emails))
        contacts = self.queue.eligible(user_id, [DEFAULT_STATUS], limit)
        if not contacts:
            self.config_repo.commit()
            return {"campaign_id": None, "queued": 0, "sent": 0, "failed": 0,
                    "message": "No eligible contacts to send (all mailed or daily limit reached)."}

        campaign = self.campaigns.create(user_id, trigger)
        result = self._run(user_id, campaign, contacts, dispatch=dispatch)
        return {"campaign_id": campaign.id, "queued": len(contacts), **result}

    def _run(self, user_id: int, campaign: Campaign, contacts: list,
             dispatch: EmailDispatchService | None = None) -> dict:
        """Process a batch: send, log, update status, finalize the campaign."""
        run_start = self._now()
        template = self.templates.require_valid(user_id)
        dispatch = dispatch or self.dispatch
        sent = failed = attempted = 0

        for contact in contacts:
            # Honour control state (relevant for background execution).
            config = self.config_repo.get(user_id)
            if campaign.status == "stopped" or (config and config.paused):
                break
            subject, html = self.templates.render(template, contact)
            # Sender display name comes from the user's Stage 15 campaign settings.
            result = dispatch.send(
                contact.email, subject, html,
                from_name=config.sender_name if config else None,
            )
            self.logging.record(user_id, campaign.id, contact, result)
            attempted += 1
            if result.success:
                contact.status = "Mailed"
                sent += 1
            else:
                contact.status = "Failed"
                failed += 1

        campaign.attempted += attempted
        campaign.sent += sent
        campaign.failed += failed
        if campaign.status != "stopped":
            campaign.status = "completed"
        campaign.finished_at = self._now()
        campaign.duration_seconds = max(0.0, (self._now() - run_start).total_seconds())
        self.campaigns.commit()
        return {"sent": sent, "failed": failed, "attempted": attempted}

    # ------------------------------------------------------------------
    # Control
    # ------------------------------------------------------------------
    def pause(self, user_id: int) -> dict:
        config = self.config_repo.get_or_create(user_id)
        config.paused = True
        active = self.campaigns.latest_active(user_id)
        if active is not None and active.status == "running":
            active.status = "paused"
        self.config_repo.commit()
        return {"paused": True, "message": "Sending paused."}

    def resume(self, user_id: int) -> dict:
        config = self.config_repo.get_or_create(user_id)
        config.paused = False
        active = self.campaigns.latest_active(user_id)
        if active is not None and active.status == "paused":
            active.status = "running"
        self.config_repo.commit()
        return {"paused": False, "message": "Sending resumed."}

    def stop(self, user_id: int) -> dict:
        config = self.config_repo.get_or_create(user_id)
        config.paused = False
        active = self.campaigns.latest_active(user_id)
        if active is not None:
            active.status = "stopped"
            active.finished_at = self._now()
        self.config_repo.commit()
        return {"stopped": True, "message": "Campaign stopped."}

    def clear_marks(self, user_id: int) -> dict:
        """Reset every contact back to Not Mailed so a campaign can start over."""
        from app.models.email_contact import EmailContact
        count = (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.status != DEFAULT_STATUS)
            .update({EmailContact.status: DEFAULT_STATUS}, synchronize_session=False)
        )
        self.db.commit()
        return {"reset": count, "message": f"Reset {count} contact(s) to Not Mailed."}

    # ------------------------------------------------------------------
    # Progress
    # ------------------------------------------------------------------
    def progress(self, user_id: int) -> dict:
        summary = self.contacts.summary(user_id)
        config = self.config_repo.get_or_create(user_id)
        self.config_repo.commit()

        total = summary["total"]
        pending = summary["not_mailed"]
        sent = summary["mailed"]
        failed = summary["failed"]
        processed = sent + failed
        percentage = round(100 * processed / total) if total else 0
        remaining_today = self._remaining_today(user_id, config.daily_limit)
        est_days = (pending + config.daily_limit - 1) // config.daily_limit if config.daily_limit else 0

        active = self.campaigns.latest_active(user_id)
        return {
            "total_contacts": total,
            "pending": pending,
            "sent": sent,
            "failed": failed,
            "remaining_today": remaining_today,
            "daily_limit": config.daily_limit,
            "percentage": percentage,
            "estimated_days_to_complete": est_days,
            "paused": config.paused,
            "active_campaign": None if active is None else {
                "id": active.id, "status": active.status,
                "attempted": active.attempted, "sent": active.sent, "failed": active.failed,
            },
        }
