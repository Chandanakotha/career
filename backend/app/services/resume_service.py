"""Business logic for the Resume Management module.

Responsibilities:
  * validate uploads (type, size, magic bytes)
  * orchestrate storage (via the storage abstraction) + database (via the repository)
  * enforce the "only one active resume per user" invariant
  * handle duplicate resume names gracefully

The service is framework-agnostic: it raises ``ResumeServiceError`` with an HTTP
status code + message, which the route layer translates into an ``HTTPException``.
"""

from __future__ import annotations

import os
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.resume import Resume
from app.repositories.resume_repository import ResumeRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.storage import StorageBackend, StorageError, get_storage

# Allowed types: only PDF and DOCX.
ALLOWED_EXTENSIONS = {"pdf", "docx"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    # Some browsers send a generic type; we still gate on extension + magic bytes.
    "application/octet-stream",
}
# Magic byte signatures used to confirm the real file type.
_PDF_MAGIC = b"%PDF"
_ZIP_MAGIC = b"PK\x03\x04"  # DOCX is a ZIP (OOXML) container.


class ResumeServiceError(Exception):
    """Domain error carrying an HTTP status code and a user-facing message."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def _extension(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lower().lstrip(".")


def _filename_stem(filename: str) -> str:
    return os.path.splitext(os.path.basename(filename or ""))[0].strip() or "Resume"


class ResumeService:
    def __init__(self, db: Session, storage: Optional[StorageBackend] = None) -> None:
        self.db = db
        self.repo = ResumeRepository(db)
        self.storage = storage or get_storage()

    # ---------- validation ----------
    def _validate_file(self, filename: str, content_type: Optional[str], data: bytes) -> str:
        """Validate an upload and return its normalised extension.

        Raises ResumeServiceError (400/413) on any validation failure.
        """
        ext = _extension(filename)
        if ext not in ALLOWED_EXTENSIONS:
            raise ResumeServiceError(
                400,
                "Unsupported file type. Only PDF (.pdf) and Word (.docx) files are allowed.",
            )

        # Content-type is advisory; reject clear mismatches but rely on magic bytes.
        if content_type and content_type not in ALLOWED_CONTENT_TYPES:
            raise ResumeServiceError(
                400,
                "Unsupported file type. Only PDF (.pdf) and Word (.docx) files are allowed.",
            )

        size = len(data)
        if size == 0:
            raise ResumeServiceError(400, "The uploaded file is empty.")
        if size > settings.MAX_FILE_SIZE:
            limit_mb = settings.MAX_FILE_SIZE // (1024 * 1024)
            raise ResumeServiceError(
                413, f"File is too large. Maximum allowed size is {limit_mb} MB."
            )

        # Confirm the bytes actually match the claimed type (blocks e.g. a .txt
        # renamed to .pdf, or an image renamed to .docx).
        if ext == "pdf" and not data.startswith(_PDF_MAGIC):
            raise ResumeServiceError(400, "The file is not a valid PDF document.")
        if ext == "docx" and not data.startswith(_ZIP_MAGIC):
            raise ResumeServiceError(400, "The file is not a valid Word (.docx) document.")

        return ext

    def _resolve_unique_name(self, user_id: int, desired: str, exclude_id: Optional[int] = None) -> str:
        """Return a name that is unique for the user, suffixing "(n)" if needed."""
        base = desired.strip()[:150] or "Resume"
        if not self.repo.name_exists(user_id, base, exclude_id=exclude_id):
            return base
        n = 2
        while True:
            candidate = f"{base} ({n})"
            if not self.repo.name_exists(user_id, candidate, exclude_id=exclude_id):
                return candidate
            n += 1

    # ---------- operations ----------
    def upload(
        self,
        user_id: int,
        filename: str,
        content_type: Optional[str],
        data: bytes,
        resume_name: Optional[str] = None,
    ) -> Resume:
        """Validate, store the file, and create the resume row.

        The first resume a user uploads (or any upload when they have no active
        resume) is automatically set active.
        """
        ext = self._validate_file(filename, content_type, data)
        display_name = self._resolve_unique_name(user_id, resume_name or _filename_stem(filename))

        key = self.storage.build_key(user_id, ext)
        try:
            self.storage.save(key, data)
        except StorageError as exc:
            raise ResumeServiceError(500, "Failed to store the uploaded file. Please try again.") from exc

        make_active = self.repo.get_active(user_id) is None
        try:
            if make_active:
                self.repo.deactivate_all(user_id)
            resume = self.repo.create(
                user_id=user_id,
                resume_name=display_name,
                file_name=os.path.basename(filename),
                file_path=key,
                file_size=len(data),
                file_type=ext,
                is_active=make_active,
            )
            self.repo.commit()
            self.repo.refresh(resume)
            return resume
        except Exception:
            # Roll back the DB and clean up the orphaned file so storage and DB stay consistent.
            self.db.rollback()
            self.storage.delete(key)
            raise

    def list_resumes(
        self, user_id: int, search: Optional[str] = None, sort: Optional[str] = None
    ) -> list[Resume]:
        """List a user's resumes.

        ``sort`` falls back to the user's saved display-order preference
        (Stage 15), then to the repository's newest-first default. The row is
        read directly rather than through PreferenceService: that service
        constructs a ResumeService of its own, and this is a hot path.
        """
        if sort is None:
            prefs = SettingsRepository(self.db).get(user_id)
            sort = prefs.resume_sort_order if prefs else None
        return self.repo.list_for_user(user_id, search=search, sort=sort)

    def get_or_404(self, user_id: int, resume_id: int) -> Resume:
        resume = self.repo.get_by_id(resume_id, user_id)
        if resume is None:
            raise ResumeServiceError(404, "Resume not found.")
        return resume

    def rename(self, user_id: int, resume_id: int, new_name: str) -> Resume:
        resume = self.get_or_404(user_id, resume_id)
        clean = new_name.strip()
        if not clean:
            raise ResumeServiceError(400, "Resume name cannot be empty.")
        if self.repo.name_exists(user_id, clean, exclude_id=resume_id):
            raise ResumeServiceError(409, "You already have another resume with this name.")
        resume.resume_name = clean[:150]
        self.repo.commit()
        self.repo.refresh(resume)
        return resume

    def replace(
        self,
        user_id: int,
        resume_id: int,
        filename: str,
        content_type: Optional[str],
        data: bytes,
    ) -> Resume:
        """Replace the underlying file of an existing resume, keeping its id/name/active flag."""
        resume = self.get_or_404(user_id, resume_id)
        ext = self._validate_file(filename, content_type, data)

        old_key = resume.file_path
        new_key = self.storage.build_key(user_id, ext)
        try:
            self.storage.save(new_key, data)
        except StorageError as exc:
            raise ResumeServiceError(500, "Failed to store the uploaded file. Please try again.") from exc

        try:
            resume.file_name = os.path.basename(filename)
            resume.file_path = new_key
            resume.file_size = len(data)
            resume.file_type = ext
            self.repo.commit()
            self.repo.refresh(resume)
        except Exception:
            self.db.rollback()
            self.storage.delete(new_key)
            raise

        # Best-effort cleanup of the old file now that the DB points at the new one.
        if old_key and old_key != new_key:
            self.storage.delete(old_key)
        return resume

    def set_active(self, user_id: int, resume_id: int) -> Resume:
        """Mark a resume active and deactivate all others for the user."""
        resume = self.get_or_404(user_id, resume_id)
        self.repo.deactivate_all(user_id, exclude_id=resume_id)
        resume.is_active = True
        self.repo.commit()
        self.repo.refresh(resume)
        return resume

    def delete(self, user_id: int, resume_id: int) -> None:
        resume = self.get_or_404(user_id, resume_id)
        was_active = resume.is_active
        key = resume.file_path
        self.repo.delete(resume)
        self.repo.commit()
        # Remove the file after the row is gone (best-effort).
        if key:
            self.storage.delete(key)
        # If we deleted the active resume, promote the most recent remaining one.
        if was_active:
            remaining = self.repo.list_for_user(user_id)
            if remaining:
                newest = remaining[0]
                newest.is_active = True
                self.repo.commit()

    def get_file(self, user_id: int, resume_id: int) -> tuple[Resume, bytes]:
        """Return (resume, file_bytes) for download/preview. Raises 404 if the file is gone."""
        resume = self.get_or_404(user_id, resume_id)
        try:
            data = self.storage.read(resume.file_path)
        except StorageError as exc:
            raise ResumeServiceError(404, "The resume file could not be found in storage.") from exc
        return resume, data
