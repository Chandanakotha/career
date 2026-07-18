from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, JSON, UniqueConstraint
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class JDMatch(Base):
    __tablename__ = "jd_matches"
    # One match per (resume, job description); re-matching upserts this row.
    __table_args__ = (
        UniqueConstraint("resume_id", "jd_id", name="uq_jd_matches_resume_jd"),
    )

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    jd_id = Column(Integer, ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True)

    match_score = Column(Integer, nullable=False)
    recommendation = Column(Text, nullable=True)
    reason = Column(Text, nullable=True)

    # Store lists or structured objects as JSON
    strengths = Column(JSON, nullable=True)
    missing_skills = Column(JSON, nullable=True)
    preparation = Column(JSON, nullable=True)
    # Per-factor score breakdown (evidence).
    breakdown = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    resume = relationship("Resume", back_populates="jd_matches")
    job_description = relationship("JobDescription", back_populates="jd_matches")
