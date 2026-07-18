from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_name = Column(String, nullable=False)
    job_title = Column(String, nullable=False)
    jd_text = Column(Text, nullable=False)

    # How the JD was provided: "paste" | "txt" | "pdf" | "docx".
    source = Column(String, nullable=False, default="paste")
    # Original file name when uploaded from a file (null for pasted text).
    file_name = Column(String, nullable=True)
    # Cached, parsed requirements profile (skills, experience, keywords, ...) so a
    # JD is parsed once and reused across matches.
    requirements = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="job_descriptions")
    jd_matches = relationship("JDMatch", back_populates="job_description", cascade="all, delete-orphan")
