"""ATS Report Service — orchestration + history.

Assembles the final scored ATS report and manages report history:

    generate()      -> reuse ATS analysis analysis, score it, persist a history row
    get_latest()    -> the most recent scored report for a resume
    list_history()  -> summaries of all past reports for a resume
    get_by_id()     -> one historical report

It keeps scoring (``ATSScoreService``) and parsing (``ATSService`` / ATS analysis)
strictly separate, and reuses cached parsed data so a resume is never re-parsed
unnecessarily. Reports are immutable: each run appends a new row, and a report is
only reused (not recreated) when the resume file is unchanged since the last one.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.ats_score_report import ATSScoreReport
from app.models.resume import Resume
from app.repositories.ats_score_report_repository import ATSScoreReportRepository
from app.services.ats_score_service import ATSScoreService
from app.services.ats_service import ATSService
from app.services.resume_service import ResumeService, ResumeServiceError


class ATSReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeService(db)
        self.analysis = ATSService(db)
        self.scorer = ATSScoreService()
        self.repo = ATSScoreReportRepository(db)

    # ------------------------------------------------------------------
    def _resolve_resume_id(self, user_id: int, resume_id: Optional[int]) -> int:
        if resume_id is not None:
            return resume_id
        active = self.resumes.repo.get_active(user_id)
        if active is None:
            raise ResumeServiceError(
                404, "No active resume found. Upload or select a resume first."
            )
        return active.id

    def _assemble(self, resume: Resume, compatibility_report: dict, scoring: dict) -> dict:
        """Merge the compatibility report with the scoring block into one report."""
        report = dict(compatibility_report)
        report.update(scoring)
        report["resume_id"] = resume.id
        report["resume_name"] = resume.resume_name
        report["file_name"] = resume.file_name
        report["file_type"] = resume.file_type
        return report

    # ------------------------------------------------------------------
    def generate(
        self, user_id: int, resume_id: Optional[int] = None, force: bool = False
    ) -> dict:
        """Produce (and persist) a scored ATS report for a resume.

        Defaults to the active resume. Reuses the latest stored report when the
        resume file is unchanged (unless ``force`` requests a fresh run), so we
        don't pile up identical reports or re-parse needlessly.
        """
        rid = self._resolve_resume_id(user_id, resume_id)
        resume = self.resumes.get_or_404(user_id, rid)
        fingerprint = ATSService._fingerprint(resume)

        # Reuse the latest report if nothing about the file changed.
        if not force:
            latest = self.repo.get_latest(user_id, rid)
            if latest is not None and latest.resume_fingerprint == fingerprint:
                return self._hydrate(latest)

        # Reuse ATS analysis parsed analysis (parses only if missing/stale).
        try:
            _, compatibility = self.analysis.get_analysis(user_id, rid, force=force)
            scoring = self.scorer.score(compatibility)
            report = self._assemble(resume, compatibility, scoring)
        except ResumeServiceError as exc:
            # Encrypted / corrupted / unreadable => a score-0 report with a clear
            # critical issue instead of a hard error (still recorded in history).
            if exc.status_code == 422:
                scoring = self.scorer.unscorable(exc.detail)
                report = self._assemble(resume, _empty_compatibility(), scoring)
            else:
                raise

        return self._persist(user_id, resume, report, fingerprint)

    def _persist(self, user_id: int, resume: Resume, report: dict, fingerprint: str) -> dict:
        try:
            row = self.repo.create(
                user_id=user_id,
                resume_id=resume.id,
                score=int(report["score"]),
                grade=report["grade"],
                report=report,
                fingerprint=fingerprint,
            )
            self.repo.commit()
            self.repo.refresh(row)
        except Exception:
            self.db.rollback()
            raise
        return self._hydrate(row)

    # ------------------------------------------------------------------
    def get_latest(self, user_id: int, resume_id: int) -> dict:
        self.resumes.get_or_404(user_id, resume_id)  # ownership + clear 404
        row = self.repo.get_latest(user_id, resume_id)
        if row is None:
            raise ResumeServiceError(
                404, "No ATS report found for this resume yet. Generate one first."
            )
        return self._hydrate(row)

    def list_history(self, user_id: int, resume_id: int) -> list[dict]:
        self.resumes.get_or_404(user_id, resume_id)
        rows = self.repo.list_for_resume(user_id, resume_id)
        return [self._summary(r) for r in rows]

    def get_by_id(self, user_id: int, report_id: int) -> dict:
        row = self.repo.get_by_id(user_id, report_id)
        if row is None:
            raise ResumeServiceError(404, "ATS report not found.")
        return self._hydrate(row)

    def get_report_row(self, user_id: int, report_id: int) -> ATSScoreReport:
        row = self.repo.get_by_id(user_id, report_id)
        if row is None:
            raise ResumeServiceError(404, "ATS report not found.")
        return row

    # ------------------------------------------------------------------
    def _hydrate(self, row: ATSScoreReport) -> dict:
        """Return the stored report enriched with its persisted identity."""
        report = dict(row.report)
        report["report_id"] = row.id
        report["resume_id"] = row.resume_id
        report["score"] = row.score
        report["grade"] = row.grade
        report["generated_at"] = row.created_at.isoformat() if row.created_at else None
        return report

    def _summary(self, row: ATSScoreReport) -> dict:
        report = row.report or {}
        return {
            "report_id": row.id,
            "resume_id": row.resume_id,
            "score": row.score,
            "grade": row.grade,
            "grade_color": report.get("grade_color"),
            "generated_at": row.created_at.isoformat() if row.created_at else None,
            "summary": report.get("summary"),
        }


def _empty_compatibility() -> dict:
    """A minimal compatibility shell used when analysis could not run at all."""
    return {
        "summary": {"passed": 0, "warning": 0, "failed": 1, "information": 0, "total": 1},
        "extracted": {},
        "group_order": [],
        "checks": [],
    }
