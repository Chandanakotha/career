"""Profile Service (Stage 15).

Owns the user's identity: display fields, profile photo, and the email change.
Password and session concerns live in :mod:`security_service` — they change for
different reasons and carry different auth requirements.

This app sends no email, so an email change is a single password-authorized step:
the current password proves ownership, and the address updates immediately. Because
the JWT subject *is* the email, the change revokes existing sessions and the caller
is handed a fresh token.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.contact_validation_service import EMAIL_RE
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
    # Email change — immediate, authorized by the current password.
    # ==================================================================
    def change_email(self, user: User, new_email: str, password: str) -> User:
        """Change the sign-in email in one step, authorized by the password.

        No email is sent to confirm the new address (this app has no mailer). The
        JWT subject is the email, so the change revokes existing sessions; the
        route mints a fresh token for the caller.
        """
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

        user.email = email
        # Revoke sessions minted under the old identity: the JWT subject changed,
        # so those tokens must stop resolving.
        user.sessions_valid_from = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(user)
        return user
