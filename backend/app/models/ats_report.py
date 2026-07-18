from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base


class ATSReport(Base):
    """Cached ATS compatibility report for a resume (Stage 6).

    One row per resume: analysing the same resume again overwrites its report so
    we never store stale duplicates. The full structured report (checks, summary,
    extracted contact info) is stored as JSON in ``report`` — no score is stored,
    scoring arrives in Stage 7.
    """

    __tablename__ = "ats_reports"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(
        Integer,
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # The full structured compatibility report (categorised checks + summary).
    report = Column(JSON, nullable=False)
    # Fingerprint of the resume file this analysis was produced from (the storage
    # key, which changes whenever the file is replaced). Used to reuse the cached
    # analysis and skip re-parsing while the underlying file is unchanged.
    resume_fingerprint = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    resume = relationship("Resume", back_populates="ats_report")
    user = relationship("User")
