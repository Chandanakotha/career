from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base


class Setting(Base):
    """Per-user preferences (Stage 15).

    One row per user, created on first read. This table holds *only* the
    preferences that have no other home. Deliberately absent:

      * daily email limit / send time / timezone -> ``EmailCampaignConfig``
        (Stage 12), which is what the campaign scheduler actually reads. This
        table used to carry duplicate columns for those three; nothing ever read
        them, and two sources of truth for one setting is how they drift apart,
        so Stage 15 removed them.
      * email signature -> ``EmailTemplate`` (Stage 12), which renders it into
        every send; sender name -> ``EmailCampaignConfig``.
      * which resume is active -> ``Resume.is_active`` (Stage 4).

    Settings that do live here are read by the modules they configure: the
    application defaults by the Stage 10 tracker, the resume display order by the
    Stage 4 list, and ``auto_run_ats`` by the Stage 5 upload flow.
    """

    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)

    # ----- Notification preferences -----
    notify_email_verification = Column(Boolean, default=True, nullable=False)
    notify_ats_complete = Column(Boolean, default=True, nullable=False)
    notify_jd_match = Column(Boolean, default=True, nullable=False)
    notify_campaign = Column(Boolean, default=True, nullable=False)
    notify_application_reminders = Column(Boolean, default=True, nullable=False)
    notify_product_updates = Column(Boolean, default=True, nullable=False)

    # ----- Resume preferences -----
    # Run an ATS score automatically after a resume upload.
    auto_run_ats = Column(Boolean, default=False, nullable=False)
    # newest | oldest | name_az | name_za
    resume_sort_order = Column(String, default="newest", nullable=False)

    # ----- Application preferences -----
    # Status a newly tracked application starts in.
    default_application_status = Column(String, default="Applied", nullable=False)
    # Sort/filter the application list falls back to when the client sends none.
    default_application_sort = Column(String, default="newest", nullable=False)
    default_application_filter = Column(String, default="All", nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="settings")
