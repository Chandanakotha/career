"""ATS Parser Service (Stage 6).

Thin orchestration layer between stored resume files and the pure
:mod:`app.utils.resume_parser` utility. Its only jobs are:

  * fetch the resume's bytes through :class:`ResumeService` (which enforces that
    the resume belongs to the requesting user), and
  * translate low-level :class:`ResumeParseError` into the shared
    :class:`~app.services.resume_service.ResumeServiceError` used by the routes.

It deliberately contains **no ATS rules** — validation lives in
:mod:`app.services.ats_validation_service`.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.services.resume_service import ResumeService, ResumeServiceError
from app.utils.resume_parser import ParsedResume, ResumeParseError, parse_resume

# Map parser failure kinds to user-facing messages + HTTP status codes.
_PARSE_ERROR_MESSAGES = {
    "empty": (422, "The resume file is empty and cannot be analysed."),
    "encrypted": (422, "The resume is password-protected. Please upload an unlocked file."),
    "corrupted": (422, "The resume file appears to be corrupted and could not be read."),
    "unsupported": (400, "Only PDF and Word (.docx) resumes can be analysed."),
}


class ATSParserService:
    """Fetches a resume file and returns its parsed representation."""

    def __init__(self, db: Session, resume_service: ResumeService | None = None) -> None:
        self.db = db
        self.resumes = resume_service or ResumeService(db)

    def parse(self, user_id: int, resume_id: int) -> tuple[Resume, ParsedResume]:
        """Return ``(resume, parsed)`` for a resume owned by ``user_id``.

        Raises :class:`ResumeServiceError` if the resume/file is missing or the
        file cannot be parsed.
        """
        resume, data = self.resumes.get_file(user_id, resume_id)
        try:
            parsed = parse_resume(data, resume.file_type)
        except ResumeParseError as exc:
            status_code, message = _PARSE_ERROR_MESSAGES.get(
                exc.kind, (422, "The resume could not be analysed.")
            )
            raise ResumeServiceError(status_code, message) from exc
        return resume, parsed

    def parse_active(self, user_id: int) -> tuple[Resume, ParsedResume]:
        """Parse the user's currently active resume (Stage 5 concept)."""
        active = self.resumes.repo.get_active(user_id)
        if active is None:
            raise ResumeServiceError(
                404, "No active resume found. Upload or select a resume first."
            )
        return self.parse(user_id, active.id)
