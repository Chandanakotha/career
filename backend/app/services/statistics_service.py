"""Statistics Service (Stage 13 — Dashboard).

Produces the dashboard's numeric overview (the "Statistics Cards") by aggregating
data that already lives in the feature modules. It performs no business logic of
its own: every figure is a count / average over existing rows, scoped by
``user_id`` so a user only ever sees their own totals.

Design rules:
  * **Aggregate, don't recompute.** Reuses the existing repository ``summary``
    helpers (applications, contacts) and cheap ``func.count`` / ``func.avg``
    queries rather than loading and re-deriving records.
  * **Read-only.** Never mutates state.
"""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import EmailLog
from app.models.jd_match import JDMatch
from app.models.job_description import JobDescription
from app.repositories.application_repository import ApplicationRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.resume_repository import ResumeRepository


class StatisticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeRepository(db)
        self.applications = ApplicationRepository(db)
        self.contacts = ContactRepository(db)

    def build(self, user_id: int) -> dict:
        """Return the full statistics block for the dashboard cards."""
        resume_stats = self._resume_stats(user_id)
        ats_stats = self._ats_stats(user_id)
        jd_stats = self._jd_stats(user_id, resume_stats["active_resume_id"])
        app_summary = self.applications.summary(user_id)
        contact_summary = self.contacts.summary(user_id)
        email_stats = self._email_stats(user_id)

        return {
            # Resumes
            "total_resumes": resume_stats["total"],
            "active_resume": resume_stats["active_resume"],
            "active_resume_id": resume_stats["active_resume_id"],
            # ATS
            "total_ats_reports": ats_stats["total"],
            "average_ats_score": ats_stats["average"],
            # Job descriptions / matching
            "total_job_descriptions": jd_stats["total"],
            "average_jd_match_score": jd_stats["average"],
            # Applications
            "applications": app_summary["total"],
            "interviews": app_summary["interviews"],
            "offers": app_summary["offers"],
            # Contacts / email
            "contacts": contact_summary["total"],
            "emails_sent": email_stats["sent"],
            "emails_failed": email_stats["failed"],
            "pending_emails": contact_summary["not_mailed"],
        }

    # ------------------------------------------------------------------
    # Individual aggregates
    # ------------------------------------------------------------------
    def _resume_stats(self, user_id: int) -> dict:
        active = self.resumes.get_active(user_id)
        return {
            "total": self.resumes.count_for_user(user_id),
            "active_resume": active.resume_name if active else None,
            "active_resume_id": active.id if active else None,
        }

    def _ats_stats(self, user_id: int) -> dict:
        total, average = (
            self.db.query(func.count(ATSScoreReport.id), func.avg(ATSScoreReport.score))
            .filter(ATSScoreReport.user_id == user_id)
            .one()
        )
        return {
            "total": total or 0,
            "average": round(average) if average is not None else 0,
        }

    def _jd_stats(self, user_id: int, active_resume_id: int | None) -> dict:
        total = (
            self.db.query(func.count(JobDescription.id))
            .filter(JobDescription.user_id == user_id)
            .scalar()
        ) or 0
        average = None
        if active_resume_id is not None:
            average = (
                self.db.query(func.avg(JDMatch.match_score))
                .join(JobDescription, JDMatch.jd_id == JobDescription.id)
                .filter(
                    JobDescription.user_id == user_id,
                    JDMatch.resume_id == active_resume_id,
                )
                .scalar()
            )
        return {"total": total, "average": round(average) if average is not None else 0}

    def _email_stats(self, user_id: int) -> dict:
        rows = (
            self.db.query(EmailLog.status, func.count(EmailLog.id))
            .filter(EmailLog.user_id == user_id)
            .group_by(EmailLog.status)
            .all()
        )
        by_status = {status: count for status, count in rows}
        return {
            "sent": by_status.get("sent", 0),
            "failed": by_status.get("failed", 0),
        }
