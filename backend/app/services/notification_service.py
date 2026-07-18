"""Notification Service (Stage 13 — Dashboard).

Derives contextual notifications and tips purely from the user's aggregated data.
There is no notifications table: every item is a rule evaluated against the
current state (do they have a resume? is the ATS report stale? did emails fail?).

To avoid duplicate queries, callers that already hold the dashboard context
(statistics + ATS/email/jobs overviews) can pass it in; otherwise the service
builds just enough context itself. Read-only.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.ats_score_report_repository import ATSScoreReportRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.statistics_service import StatisticsService

# A single static product announcement (Analytics arrives in Stage 14).
_ANNOUNCEMENT = {
    "id": "announcement-analytics",
    "type": "info",
    "title": "Analytics is coming soon",
    "message": "A full analytics dashboard is on the way to visualise your career progress.",
    "action_label": "Preview",
    "action_path": "/analytics",
}


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeRepository(db)
        self.ats_reports = ATSScoreReportRepository(db)

    def build(
        self,
        user_id: int,
        *,
        stats: Optional[dict] = None,
        ats: Optional[dict] = None,
        email: Optional[dict] = None,
        jobs: Optional[dict] = None,
    ) -> dict:
        """Return ``{"notifications": [...], "tips": [...]}``."""
        stats = stats if stats is not None else StatisticsService(self.db).build(user_id)
        ats = ats if ats is not None else self.ats_context(user_id)
        return {
            "notifications": self._notifications(stats, ats, email),
            "tips": self._tips(stats, ats, email, jobs),
        }

    # ------------------------------------------------------------------
    # Context helpers (used when the caller doesn't supply one)
    # ------------------------------------------------------------------
    def ats_context(self, user_id: int) -> dict:
        """Minimal ATS state needed for staleness rules."""
        active = self.resumes.get_active(user_id)
        if active is None:
            return {"has_active_resume": False, "has_report": False, "outdated": False}
        latest = self.ats_reports.get_latest(user_id, active.id)
        outdated = False
        if latest is not None and active.updated_at and latest.created_at:
            outdated = active.updated_at > latest.created_at
        return {
            "has_active_resume": True,
            "has_report": latest is not None,
            "outdated": outdated,
        }

    # ------------------------------------------------------------------
    # Rules
    # ------------------------------------------------------------------
    def _notifications(self, stats: dict, ats: dict, email: Optional[dict]) -> list[dict]:
        out: list[dict] = []

        if stats["total_resumes"] == 0:
            out.append({
                "id": "no-resume",
                "type": "warning",
                "title": "No resume uploaded",
                "message": "Upload a resume to unlock ATS scoring and job matching.",
                "action_label": "Upload Resume",
                "action_path": "/resume/upload",
            })
        elif not stats["active_resume"]:
            out.append({
                "id": "no-active-resume",
                "type": "warning",
                "title": "No active resume",
                "message": "Mark one of your resumes as active to power the dashboard.",
                "action_label": "Manage Resumes",
                "action_path": "/resume",
            })

        if ats.get("has_active_resume"):
            if not ats.get("has_report"):
                out.append({
                    "id": "ats-missing",
                    "type": "info",
                    "title": "Run an ATS check",
                    "message": "Your active resume hasn't been scored yet.",
                    "action_label": "Run ATS Check",
                    "action_path": "/ats-checker",
                })
            elif ats.get("outdated"):
                out.append({
                    "id": "ats-outdated",
                    "type": "warning",
                    "title": "ATS report outdated",
                    "message": "Your resume changed since the last scan. Re-run the ATS check.",
                    "action_label": "Re-run ATS Check",
                    "action_path": "/ats-checker",
                })

        if stats["contacts"] == 0:
            out.append({
                "id": "no-contacts",
                "type": "info",
                "title": "No contacts imported",
                "message": "Import contacts to start your cold email outreach.",
                "action_label": "Import Contacts",
                "action_path": "/cold-emails",
            })

        if email:
            if email.get("failed", 0) > 0:
                out.append({
                    "id": "email-failed",
                    "type": "error",
                    "title": "Email campaign failures",
                    "message": f"{email['failed']} email(s) failed to send. Retry the campaign.",
                    "action_label": "Open Campaign",
                    "action_path": "/cold-emails/campaign",
                })
            limit = email.get("daily_limit", 0)
            if limit and email.get("remaining_today", limit) == 0 and email.get("pending", 0) > 0:
                out.append({
                    "id": "daily-limit",
                    "type": "warning",
                    "title": "Daily email limit reached",
                    "message": "You've hit today's send limit. Sending resumes tomorrow.",
                    "action_label": "View Campaign",
                    "action_path": "/cold-emails/campaign",
                })

        out.append(_ANNOUNCEMENT)
        return out

    def _tips(self, stats: dict, ats: dict, email: Optional[dict], jobs: Optional[dict]) -> list[dict]:
        tips: list[dict] = []

        if ats.get("has_active_resume") and (not ats.get("has_report") or ats.get("outdated")):
            tips.append({
                "id": "tip-ats",
                "title": "Keep your ATS score fresh",
                "message": "Run an ATS analysis after updating your resume.",
                "action_label": "Run ATS Check",
                "action_path": "/ats-checker",
            })

        if jobs and (jobs.get("recommended_count") or 0) > 0:
            tips.append({
                "id": "tip-high-match",
                "title": "High-match jobs waiting",
                "message": f"You have {jobs['recommended_count']} strongly-matched job(s). Apply now.",
                "action_label": "View Matches",
                "action_path": "/jd-matching",
            })

        if email and email.get("failed", 0) > 0:
            tips.append({
                "id": "tip-retry",
                "title": "Retry failed emails",
                "message": "Some emails failed to send. Retry the failed campaign.",
                "action_label": "Open Campaign",
                "action_path": "/cold-emails/campaign",
            })

        if stats["total_resumes"] == 0 or stats["contacts"] == 0:
            tips.append({
                "id": "tip-complete-profile",
                "title": "Complete your setup",
                "message": "Upload a resume and import contacts to unlock every feature.",
                "action_label": "Get Started",
                "action_path": "/resume/upload",
            })

        if stats["applications"] == 0 and stats["total_job_descriptions"] > 0:
            tips.append({
                "id": "tip-track-apps",
                "title": "Track your applications",
                "message": "Mark matched jobs as applied to track them here.",
                "action_label": "View Jobs",
                "action_path": "/jd-matching",
            })

        if not tips:
            tips.append({
                "id": "tip-default",
                "title": "You're all set",
                "message": "Everything looks up to date. Keep applying and stay consistent!",
                "action_label": None,
                "action_path": None,
            })
        return tips
