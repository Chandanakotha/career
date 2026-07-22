from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.session import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # Account status fields
    is_verified = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Recovery code for the email-free password reset flow. Stored as a bcrypt
    # hash of the normalized code (never the plaintext); the plaintext is shown to
    # the user exactly once, at signup or when they regenerate it. A null hash
    # means the account predates the feature and must regenerate a code (from a
    # logged-in session) before it can recover a forgotten password.
    recovery_code_hash = Column(String, nullable=True)

    # Profile fields (Stage 15). All optional except full_name above.
    job_title = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    github_url = Column(String, nullable=True)
    portfolio_url = Column(String, nullable=True)
    # Storage key of the profile photo (same StorageBackend the resumes use).
    avatar_key = Column(String, nullable=True)

    # Session tracking (Stage 15).
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    # "Logout from all devices": tokens issued before this instant are rejected.
    # Null means nothing has ever been revoked.
    sessions_valid_from = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    email_contacts = relationship("EmailContact", back_populates="user", cascade="all, delete-orphan")
    email_templates = relationship("EmailTemplate", back_populates="user", cascade="all, delete-orphan")
    settings = relationship("Setting", back_populates="user", cascade="all, delete-orphan", uselist=False)
    gmail_account = relationship("GmailAccount", back_populates="user", cascade="all, delete-orphan", uselist=False)