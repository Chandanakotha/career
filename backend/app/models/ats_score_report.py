from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base


class ATSScoreReport(Base):
    """A single scored ATS report snapshot (Stage 7 — history).

    Unlike the one-per-resume analysis cache (:class:`ATSReport`), this table is an
    append-only history: every scoring run inserts a new row and previous reports
    are never overwritten. When a resume's file changes a fresh report is created,
    so users can look back at how their ATS compatibility evolved.

    The full scored report (score, grade, category breakdown, strengths, critical
    issues, recommendations + the underlying Stage 6 checks) is stored as JSON in
    ``report``. ``score`` and ``grade`` are denormalised into columns so history
    lists can be rendered without deserialising every report.
    """

    __tablename__ = "ats_score_reports"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(
        Integer,
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Overall ATS compatibility score, 0-100.
    score = Column(Integer, nullable=False)
    # Human-readable grade, e.g. "Excellent", "Good", "Poor".
    grade = Column(String, nullable=False)
    # Fingerprint (storage key) of the resume file this report scored.
    resume_fingerprint = Column(String, nullable=True)
    # The full structured scored report.
    report = Column(JSON, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationships
    resume = relationship("Resume", back_populates="ats_score_reports")
    user = relationship("User")
