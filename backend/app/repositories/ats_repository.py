"""Data-access layer for ATS reports.

Only reads/writes ``ATSReport`` rows; every query is scoped by ``user_id`` so a
caller can never reach another user's report. Business rules (parsing,
validation) live in the service layer.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.ats_report import ATSReport


class ATSRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_resume(self, user_id: int, resume_id: int) -> Optional[ATSReport]:
        return (
            self.db.query(ATSReport)
            .filter(ATSReport.resume_id == resume_id, ATSReport.user_id == user_id)
            .first()
        )

    def upsert(
        self,
        user_id: int,
        resume_id: int,
        report: dict,
        fingerprint: str | None = None,
    ) -> ATSReport:
        """Create or overwrite the (single) analysis cache for a resume."""
        existing = self.get_for_resume(user_id, resume_id)
        if existing is not None:
            existing.report = report
            existing.resume_fingerprint = fingerprint
            self.db.flush()
            return existing
        row = ATSReport(
            user_id=user_id,
            resume_id=resume_id,
            report=report,
            resume_fingerprint=fingerprint,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, row: ATSReport) -> None:
        self.db.refresh(row)
