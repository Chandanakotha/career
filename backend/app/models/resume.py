from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, BigInteger
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    resume_name = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    # File size stored in bytes. BigInteger is safe for large uploads.
    file_size = Column(BigInteger, nullable=False, default=0)
    # File type / extension, e.g. "pdf" or "docx".
    file_type = Column(String, nullable=False, default="")
    # Only one resume per user may be active at a time (enforced in the service layer).
    is_active = Column(Boolean, default=False, nullable=False)

    # created_at doubles as the "uploaded_at" timestamp exposed by the API.
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="resumes")
    jd_matches = relationship("JDMatch", back_populates="resume", cascade="all, delete-orphan")
    ats_report = relationship(
        "ATSReport",
        back_populates="resume",
        cascade="all, delete-orphan",
        uselist=False,
    )
    ats_score_reports = relationship(
        "ATSScoreReport",
        back_populates="resume",
        cascade="all, delete-orphan",
        order_by="ATSScoreReport.created_at.desc()",
    )
