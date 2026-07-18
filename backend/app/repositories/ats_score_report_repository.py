"""Data-access layer for scored ATS reports (Stage 7 history).

Append-only: :meth:`create` always inserts a new row so previous reports are
preserved. Every query is scoped by ``user_id`` for ownership safety.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.ats_score_report import ATSScoreReport


class ATSScoreReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        user_id: int,
        resume_id: int,
        score: int,
        grade: str,
        report: dict,
        fingerprint: Optional[str] = None,
    ) -> ATSScoreReport:
        row = ATSScoreReport(
            user_id=user_id,
            resume_id=resume_id,
            score=score,
            grade=grade,
            report=report,
            resume_fingerprint=fingerprint,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_latest(self, user_id: int, resume_id: int) -> Optional[ATSScoreReport]:
        return (
            self.db.query(ATSScoreReport)
            .filter(ATSScoreReport.user_id == user_id, ATSScoreReport.resume_id == resume_id)
            .order_by(ATSScoreReport.created_at.desc(), ATSScoreReport.id.desc())
            .first()
        )

    def list_for_resume(self, user_id: int, resume_id: int) -> list[ATSScoreReport]:
        return (
            self.db.query(ATSScoreReport)
            .filter(ATSScoreReport.user_id == user_id, ATSScoreReport.resume_id == resume_id)
            .order_by(ATSScoreReport.created_at.desc(), ATSScoreReport.id.desc())
            .all()
        )

    def get_by_id(self, user_id: int, report_id: int) -> Optional[ATSScoreReport]:
        return (
            self.db.query(ATSScoreReport)
            .filter(ATSScoreReport.id == report_id, ATSScoreReport.user_id == user_id)
            .first()
        )

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, row: ATSScoreReport) -> None:
        self.db.refresh(row)
