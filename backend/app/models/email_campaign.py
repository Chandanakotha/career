"""Cold email campaign models (Stage 12): scheduler config, campaign runs, logs."""

from sqlalchemy import Column, Integer, String, Text, Boolean, Date, DateTime, Float, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base


class EmailCampaignConfig(Base):
    """Per-user scheduler + campaign configuration (one row per user)."""

    __tablename__ = "email_campaign_configs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)

    # Scheduler
    scheduler_enabled = Column(Boolean, nullable=False, default=False)
    send_time = Column(String, nullable=False, default="09:00")   # "HH:MM"
    timezone = Column(String, nullable=False, default="UTC")
    daily_limit = Column(Integer, nullable=False, default=30)
    # Date of the last scheduled run — enforces "one scheduled run per day".
    last_run_date = Column(Date, nullable=True)
    # When True, sending is paused: no new emails go out until resumed.
    paused = Column(Boolean, nullable=False, default=False)

    # Display name outreach is sent as, e.g. "Jordan Blake <onboarding@resend.dev>".
    # Null falls back to the provider's configured MAIL_FROM address alone.
    sender_name = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User")


class Campaign(Base):
    """A single campaign run (send-now, scheduled or retry)."""

    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    trigger = Column(String, nullable=False, default="send_now")  # send_now | scheduled | retry
    # running | paused | stopped | completed
    status = Column(String, nullable=False, default="running", index=True)

    attempted = Column(Integer, nullable=False, default=0)
    sent = Column(Integer, nullable=False, default=0)
    failed = Column(Integer, nullable=False, default=0)
    duration_seconds = Column(Float, nullable=True)

    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User")
    logs = relationship("EmailLog", back_populates="campaign", cascade="all, delete-orphan")


class EmailLog(Base):
    """One record per email send attempt."""

    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=True, index=True)
    contact_id = Column(Integer, ForeignKey("email_contacts.id", ondelete="SET NULL"), nullable=True)

    recipient = Column(String, nullable=False)
    status = Column(String, nullable=False)          # sent | failed
    failure_reason = Column(Text, nullable=True)
    provider_response = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    campaign = relationship("Campaign", back_populates="logs")
