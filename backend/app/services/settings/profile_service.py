"""Profile Service (Stage 15).

Owns the user's identity: display fields, profile photo, and the email-change
flow. Password and session concerns live in :mod:`security_service` — they change
for different reasons and carry different auth requirements.

Email changes are deliberately two-step: the current password proves it's really
the account owner, then an OTP sent *to the new address* proves they own that
address. The requested address parks in ``User.pending_email`` until verified, so
a request never touches the live address.
"""

from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.contact_validation_service import EMAIL_RE
from app.services.email import EmailService
from app.services.resume_service import ResumeServiceError
from app.services.storage import StorageBackend, StorageError, get_storage
from app.utils.security import verify_password

# Profile photos: small, and only formats a browser will render inline.
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
_IMAGE_MIME = {
    "png": "image/png", "jpg": "image/jpeg",
    "jpeg": "image/jpeg", "webp": "image/webp",
}
MAX_AVATAR_BYTES = 2 * 1024 * 1024  # 2 MB

OTP_TTL_MINUTES = 10
MAX_OTP_ATTEMPTS = 5

# Editable free-text profile fields (full_name is handled separately: required).
_URL_FIELDS = ("linkedin_url", "github_url", "portfolio_url")


def _clean_url(value: str, label: str) -> Optional[str]:
    """Normalise an optional profile URL. Empty string clears it."""
    url = (value or "").strip()
    if not url:
        return None
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    # Cheap sanity check — a host with a dot. Not a full URL parser: these are
    # display links, and over-validating rejects legitimate addresses.
    host = url.split("//", 1)[-1].split("/", 1)[0]
    if "." not in host or len(host) < 4:
        raise ResumeServiceError(422, f"{label} does not look like a valid URL.")
    return url[:500]


class ProfileService:
    def __init__(self, db: Session, storage: Optional[StorageBackend] = None) -> None:
        self.db = db
        self.storage = storage or get_storage()

    # ==================================================================
    # Read
    # ==================================================================
    def get(self, user: User) -> dict:
        return {
            "full_name": user.full_name,
            "email": user.email,
            "job_title": user.job_title,
            "linkedin_url": user.linkedin_url,
            "github_url": user.github_url,
            "portfolio_url": user.portfolio_url,
            "has_photo": bool(user.avatar_key),
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "pending_email": user.pending_email,
        }

    # ==================================================================
    # Update — only the fields actually supplied are touched.
    # ==================================================================
    def update(
        self,
        user: User,
        *,
        full_name: Optional[str] = None,
        job_title: Optional[str] = None,
        linkedin_url: Optional[str] = None,
        github_url: Optional[str] = None,
        portfolio_url: Optional[str] = None,
    ) -> dict:
        if full_name is not None:
            name = full_name.strip()
            if not name:
                raise ResumeServiceError(422, "Full name cannot be empty.")
            user.full_name = name[:100]

        if job_title is not None:
            user.job_title = job_title.strip()[:120] or None

        labels = {"linkedin_url": "LinkedIn URL", "github_url": "GitHub URL",
                  "portfolio_url": "Portfolio URL"}
        for field, value in (
            ("linkedin_url", linkedin_url),
            ("github_url", github_url),
            ("portfolio_url", portfolio_url),
        ):
            if value is not None:
                setattr(user, field, _clean_url(value, labels[field]))

        self.db.commit()
        self.db.refresh(user)
        return self.get(user)

    # ==================================================================
    # Profile photo — stored via the same backend the resumes use.
    # ==================================================================
    def upload_photo(self, user: User, filename: str, content_type: Optional[str], data: bytes) -> dict:
        ext = (filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise ResumeServiceError(
                422, f"Unsupported image type. Use {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}."
            )
        if not data:
            raise ResumeServiceError(422, "The uploaded image is empty.")
        if len(data) > MAX_AVATAR_BYTES:
            raise ResumeServiceError(413, "Profile photo must be 2 MB or smaller.")
        if content_type and not content_type.startswith("image/"):
            raise ResumeServiceError(422, "The uploaded file is not an image.")

        previous = user.avatar_key
        key = f"avatars/{user.id}/{uuid.uuid4().hex}.{ext}"
        try:
            self.storage.save(key, data)
        except StorageError as exc:
            raise ResumeServiceError(500, f"Could not save the photo: {exc}")

        user.avatar_key = key
        self.db.commit()
        self.db.refresh(user)

        # Best-effort cleanup; a leftover orphan must never fail the request.
        if previous:
            try:
                self.storage.delete(previous)
            except StorageError:
                pass
        return self.get(user)

    def read_photo(self, user: User) -> tuple[bytes, str]:
        if not user.avatar_key:
            raise ResumeServiceError(404, "No profile photo uploaded.")
        try:
            data = self.storage.read(user.avatar_key)
        except StorageError:
            raise ResumeServiceError(404, "Profile photo is no longer available.")
        ext = user.avatar_key.rsplit(".", 1)[-1].lower()
        return data, _IMAGE_MIME.get(ext, "application/octet-stream")

    def delete_photo(self, user: User) -> dict:
        if user.avatar_key:
            try:
                self.storage.delete(user.avatar_key)
            except StorageError:
                pass
            user.avatar_key = None
            self.db.commit()
            self.db.refresh(user)
        return self.get(user)

    # ==================================================================
    # Email change — password, then OTP to the new address.
    # ==================================================================
    def request_email_change(self, user: User, new_email: str, password: str) -> dict:
        if not verify_password(password or "", user.hashed_password):
            raise ResumeServiceError(401, "Your current password is incorrect.")

        email = (new_email or "").strip().lower()
        if not EMAIL_RE.match(email):
            raise ResumeServiceError(422, "Enter a valid email address.")
        if email == (user.email or "").lower():
            raise ResumeServiceError(400, "That is already your email address.")
        taken = self.db.query(User).filter(User.email == email, User.id != user.id).first()
        if taken is not None:
            raise ResumeServiceError(409, "That email address is already in use.")

        code = f"{secrets.randbelow(900000) + 100000:06d}"
        user.pending_email = email
        user.otp_code = code
        user.otp_expiry = datetime.now(timezone.utc) + timedelta(minutes=OTP_TTL_MINUTES)
        user.otp_attempts = 0
        self.db.commit()

        # Sent to the NEW address: that is what the code proves ownership of.
        EmailService.send_otp_email(email, code)
        return {
            "pending_email": email,
            "message": f"We sent a 6-digit code to {email}. Enter it to confirm the change.",
        }

    def verify_email_change(self, user: User, code: str) -> User:
        if not user.pending_email:
            raise ResumeServiceError(400, "There is no pending email change to confirm.")
        if user.otp_attempts is not None and user.otp_attempts >= MAX_OTP_ATTEMPTS:
            raise ResumeServiceError(429, "Too many incorrect attempts. Request a new code.")

        expiry = user.otp_expiry
        if expiry is not None and expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        if expiry is None or expiry < datetime.now(timezone.utc):
            raise ResumeServiceError(400, "That code has expired. Request a new one.")

        if (code or "").strip() != (user.otp_code or ""):
            user.otp_attempts = (user.otp_attempts or 0) + 1
            self.db.commit()
            raise ResumeServiceError(400, "That code is incorrect.")

        # Re-check at the last moment: the address may have been taken while the
        # code was in flight.
        taken = self.db.query(User).filter(
            User.email == user.pending_email, User.id != user.id
        ).first()
        if taken is not None:
            raise ResumeServiceError(409, "That email address is already in use.")

        user.email = user.pending_email
        user.pending_email = None
        user.otp_code = None
        user.otp_expiry = None
        user.otp_attempts = 0
        user.is_verified = True
        self.db.commit()
        self.db.refresh(user)
        return user

    def cancel_email_change(self, user: User) -> dict:
        user.pending_email = None
        user.otp_code = None
        user.otp_expiry = None
        user.otp_attempts = 0
        self.db.commit()
        self.db.refresh(user)
        return self.get(user)
