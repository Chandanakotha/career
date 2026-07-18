"""Data-access for campaigns, email logs and the campaign/scheduler config.

Grouped here because the three are tightly related; each class is a distinct
repository with a single responsibility. All queries are scoped by ``user_id``.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.email_campaign import Campaign, EmailCampaignConfig, EmailLog


class CampaignConfigRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Optional[EmailCampaignConfig]:
        return self.db.query(EmailCampaignConfig).filter(EmailCampaignConfig.user_id == user_id).first()

    def get_or_create(self, user_id: int) -> EmailCampaignConfig:
        config = self.get(user_id)
        if config is None:
            config = EmailCampaignConfig(user_id=user_id)
            self.db.add(config)
            self.db.flush()
        return config

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, config: EmailCampaignConfig) -> None:
        self.db.refresh(config)


class CampaignRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user_id: int, trigger: str) -> Campaign:
        campaign = Campaign(user_id=user_id, trigger=trigger, status="running")
        self.db.add(campaign)
        self.db.flush()
        return campaign

    def get(self, user_id: int, campaign_id: int) -> Optional[Campaign]:
        return (
            self.db.query(Campaign)
            .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
            .first()
        )

    def latest_active(self, user_id: int) -> Optional[Campaign]:
        return (
            self.db.query(Campaign)
            .filter(Campaign.user_id == user_id, Campaign.status.in_(["running", "paused"]))
            .order_by(Campaign.started_at.desc(), Campaign.id.desc())
            .first()
        )

    def history(self, user_id: int, page: int, page_size: int) -> tuple[list[Campaign], int]:
        query = self.db.query(Campaign).filter(Campaign.user_id == user_id)
        total = query.order_by(None).count()
        rows = (
            query.order_by(Campaign.started_at.desc(), Campaign.id.desc())
            .offset((max(1, page) - 1) * page_size).limit(page_size).all()
        )
        return rows, total

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, campaign: Campaign) -> None:
        self.db.refresh(campaign)


class EmailLogRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, **fields) -> EmailLog:
        log = EmailLog(**fields)
        self.db.add(log)
        self.db.flush()
        return log

    def list(self, user_id: int, status: str | None, campaign_id: int | None,
             page: int, page_size: int) -> tuple[list[EmailLog], int]:
        query = self.db.query(EmailLog).filter(EmailLog.user_id == user_id)
        if status:
            query = query.filter(EmailLog.status == status)
        if campaign_id:
            query = query.filter(EmailLog.campaign_id == campaign_id)
        total = query.order_by(None).count()
        rows = (
            query.order_by(EmailLog.sent_at.desc(), EmailLog.id.desc())
            .offset((max(1, page) - 1) * page_size).limit(page_size).all()
        )
        return rows, total

    def sent_count_on(self, user_id: int, day: date) -> int:
        """Number of successfully sent emails on a given date (daily-limit math)."""
        start = datetime(day.year, day.month, day.day)
        end = datetime(day.year, day.month, day.day, 23, 59, 59)
        return (
            self.db.query(func.count(EmailLog.id))
            .filter(
                EmailLog.user_id == user_id,
                EmailLog.status == "sent",
                EmailLog.sent_at >= start,
                EmailLog.sent_at <= end,
            )
            .scalar()
        ) or 0

    def commit(self) -> None:
        self.db.commit()
