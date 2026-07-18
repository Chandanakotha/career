from sqlalchemy import Column, Integer, String, Text, Date, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    # Optional link back to the job description this application came from (Stage 9
    # "Mark as Applied"). Nullable so applications added manually still work, and
    # SET NULL so deleting a JD keeps the application record for the tracker.
    jd_id = Column(Integer, ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True, index=True)
    company_name = Column(String, nullable=False)
    job_title = Column(String, nullable=False)
    applied_date = Column(Date, nullable=False)
    status = Column(String, default="Applied", nullable=False, index=True)
    job_link = Column(String, nullable=True)
    # Free-form personal notes (Stage 10).
    notes = Column(Text, nullable=True)
    # Snapshot of the match evidence at apply time (so the tracker can show the
    # original score/recommendation without re-matching).
    match_score = Column(Integer, nullable=True)
    recommendation = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="applications")
