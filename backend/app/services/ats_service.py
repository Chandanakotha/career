"""ATS Service (Stage 6) — orchestration.

Ties the parsing and validation layers together and persists the result:

    analyze()  -> parse the resume, run compatibility checks, cache + return
    get_report -> return a previously generated report

Ownership is enforced end-to-end because file access flows through
:class:`ResumeService`, and every DB query is scoped by ``user_id``. No score is
produced or stored — this stage only reports compatibility findings.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.repositories.ats_repository import ATSRepository
from app.services.ats_parser_service import ATSParserService
from app.services.ats_validation_service import ATSValidationService
from app.services.resume_service import ResumeService, ResumeServiceError


class ATSService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeService(db)
        self.parser = ATSParserService(db, resume_service=self.resumes)
        self.validator = ATSValidationService()
        self.repo = ATSRepository(db)

    def _resolve_resume_id(self, user_id: int, resume_id: Optional[int]) -> int:
        """Return an explicit resume id, or fall back to the user's active resume."""
        if resume_id is not None:
            return resume_id
        active = self.resumes.repo.get_active(user_id)
        if active is None:
            raise ResumeServiceError(
                404, "No active resume found. Upload or select a resume first."
            )
        return active.id

    @staticmethod
    def _fingerprint(resume: Resume) -> str:
        """A stable signature of the resume *file*; changes when the file is
        replaced (the storage key is a fresh uuid on every replace)."""
        return resume.file_path or ""

    def get_analysis(
        self, user_id: int, resume_id: int, force: bool = False
    ) -> tuple[Resume, dict]:
        """Return ``(resume, compatibility_report)``, reusing the cached analysis
        when the resume file is unchanged.

        This is the single source of Stage 6 parsed data. Stage 7 scoring calls it
        with ``force=False`` so a resume is never re-parsed unnecessarily; the
        cache is refreshed only when missing, stale (file replaced) or forced.
        """
        resume = self.resumes.get_or_404(user_id, resume_id)
        fingerprint = self._fingerprint(resume)

        if not force:
            cached = self.repo.get_for_resume(user_id, resume_id)
            if cached is not None and cached.resume_fingerprint == fingerprint:
                report = dict(cached.report)
                report["analyzed_at"] = (
                    cached.updated_at.isoformat() if cached.updated_at else None
                )
                return resume, report

        _, parsed = self.parser.parse(user_id, resume_id)
        report = self.validator.validate(resume, parsed)
        try:
            row = self.repo.upsert(user_id, resume.id, report, fingerprint=fingerprint)
            self.repo.commit()
            self.repo.refresh(row)
            report["analyzed_at"] = row.updated_at.isoformat() if row.updated_at else None
        except Exception:
            self.db.rollback()
            raise
        return resume, report

    def analyze(self, user_id: int, resume_id: Optional[int] = None,
                force: bool = True) -> dict:
        """Parse + validate a resume and cache the report (Stage 6 endpoint).

        Defaults to the active resume when ``resume_id`` is omitted.
        """
        rid = self._resolve_resume_id(user_id, resume_id)
        _, report = self.get_analysis(user_id, rid, force=force)
        return report

    def get_report(self, user_id: int, resume_id: int) -> dict:
        """Return the cached report for a resume, or raise 404 if none exists."""
        # Confirm ownership of the resume first (clear 404 for other users' ids).
        self.resumes.get_or_404(user_id, resume_id)
        row = self.repo.get_for_resume(user_id, resume_id)
        if row is None:
            raise ResumeServiceError(
                404, "No ATS report found for this resume yet. Run an analysis first."
            )
        report = dict(row.report)
        report["analyzed_at"] = row.updated_at.isoformat() if row.updated_at else None
        return report

    def get_resume(self, user_id: int, resume_id: int) -> Resume:
        return self.resumes.get_or_404(user_id, resume_id)
