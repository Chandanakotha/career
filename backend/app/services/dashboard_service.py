"""Dashboard Service (Stage 13) — aggregation & orchestration.

The single entry point behind the ``/api/dashboard`` endpoints. It owns no
feature logic: it composes data that already lives in the modules —

  * statistics            -> :class:`StatisticsService`
  * recent activity feed  -> :class:`RecentActivityService`
  * notifications & tips  -> :class:`NotificationService`
  * job matching overview -> :class:`JobService` (``list_jobs`` summary)
  * cold email overview   -> :class:`CampaignService` (``progress``)
  * ATS overview / trend  -> ATS score-report history
  * applications overview -> a single grouped status count + recent rows

Everything is scoped by ``user_id`` (users only ever see their own data) and the
whole payload is read-only. It is built to be assembled in one request so the
frontend can render the dashboard from a single ``GET /api/dashboard`` call.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_score_report import ATSScoreReport
from app.models.email_contact import EmailContact
from app.models.job_description import JobDescription
from app.models.resume import Resume
from app.repositories.ats_score_report_repository import ATSScoreReportRepository
from app.repositories.campaign_repository import CampaignRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.application_service import ApplicationService
from app.services.campaign_service import CampaignService
from app.services.job_service import JobService
from app.services.notification_service import NotificationService
from app.services.recent_activity_service import RecentActivityService
from app.services.statistics_service import StatisticsService
from app.utils.application_status import RESPONSE_STATUSES, STATUS_GROUPS

# Buckets for the JD match-score distribution chart.
_MATCH_BUCKETS = [
    ("90-100", 90, 101),
    ("80-89", 80, 90),
    ("70-79", 70, 80),
    ("60-69", 60, 70),
    ("Below 60", 0, 60),
]
# How many rows a single search category returns.
_SEARCH_LIMIT = 5


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeRepository(db)
        self.ats_reports = ATSScoreReportRepository(db)
        self.campaigns = CampaignRepository(db)
        self.stats_service = StatisticsService(db)
        self.activity_service = RecentActivityService(db)
        self.notification_service = NotificationService(db)

    # ------------------------------------------------------------------
    # Full dashboard payload (GET /api/dashboard)
    # ------------------------------------------------------------------
    def overview(self, user_id: int) -> dict:
        active = self.resumes.get_active(user_id)

        stats = self.stats_service.build(user_id)
        ats = self._ats_overview(user_id, active)
        jobs = self._jobs_overview(user_id)
        applications = self._applications_overview(user_id)
        email = self._email_overview(user_id)
        recent_items = self._recent_items(user_id, active)
        charts = self._charts(applications, ats, jobs, email)
        activity = self.activity_service.build(user_id)
        notif = self.notification_service.build(
            user_id, stats=stats, ats=ats["context"], email=email, jobs=jobs,
        )

        return {
            "user": self._user_block(user_id),
            "stats": stats,
            "ats": ats["overview"],
            "jobs": jobs,
            "applications": applications,
            "email": email,
            "recent_items": recent_items,
            "charts": charts,
            "activity": activity,
            "notifications": notif["notifications"],
            "tips": notif["tips"],
        }

    def stats(self, user_id: int) -> dict:
        return self.stats_service.build(user_id)

    def activity(self, user_id: int, limit: int = 12) -> list[dict]:
        return self.activity_service.build(user_id, limit=limit)

    def notifications(self, user_id: int) -> dict:
        return self.notification_service.build(
            user_id, email=self._email_overview(user_id), jobs=self._jobs_overview(user_id),
        )

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------
    def _user_block(self, user_id: int) -> dict:
        from app.models.user import User
        user = self.db.query(User).filter(User.id == user_id).first()
        if user is None:
            return {}
        return {
            "full_name": user.full_name,
            "email": user.email,
            "member_since": user.created_at.isoformat() if user.created_at else None,
        }

    def _ats_overview(self, user_id: int, active: Optional[Resume]) -> dict:
        """Return both the display overview and a small context block for rules."""
        if active is None:
            overview = {
                "has_active_resume": False, "resume_id": None, "resume_name": None,
                "latest_score": None, "previous_score": None, "trend": None,
                "grade": None, "last_scan_date": None, "trend_points": [],
            }
            return {"overview": overview, "context": {
                "has_active_resume": False, "has_report": False, "outdated": False,
            }}

        history = self.ats_reports.list_for_resume(user_id, active.id)  # newest first
        latest = history[0] if history else None
        previous = history[1] if len(history) > 1 else None
        trend = (latest.score - previous.score) if (latest and previous) else None
        # Chronological points (oldest -> newest), capped for a compact sparkline.
        points = [
            {"date": r.created_at.isoformat() if r.created_at else None, "score": r.score}
            for r in reversed(history[:10])
        ]
        outdated = bool(
            latest and active.updated_at and latest.created_at
            and active.updated_at > latest.created_at
        )
        overview = {
            "has_active_resume": True,
            "resume_id": active.id,
            "resume_name": active.resume_name,
            "latest_score": latest.score if latest else None,
            "previous_score": previous.score if previous else None,
            "trend": trend,
            "grade": latest.grade if latest else None,
            "last_scan_date": latest.created_at.isoformat() if (latest and latest.created_at) else None,
            "trend_points": points,
        }
        return {"overview": overview, "context": {
            "has_active_resume": True, "has_report": latest is not None, "outdated": outdated,
        }}

    def _jobs_overview(self, user_id: int) -> dict:
        """Reuse JobService's list (summary + matched jobs) — no duplicate logic."""
        result = JobService(self.db).list_jobs(user_id, sort="score_desc", page=1, page_size=100)
        summary = result["summary"]
        matched = [j for j in result["jobs"] if j.get("match")]

        def brief(j: dict) -> dict:
            return {
                "id": j["id"],
                "company_name": j["company_name"],
                "job_title": j["job_title"],
                "match_score": j["match"]["match_score"],
                "recommendation": j["match"].get("recommendation"),
            }

        top = [brief(j) for j in matched[:5]]
        needs_improvement = [
            brief(j) for j in sorted(matched, key=lambda x: x["match"]["match_score"])
            if j["match"]["match_score"] < 60
        ][:5]

        # Distribution is bucketed over ALL matched scores, not just the samples.
        all_scores = [j["match"]["match_score"] for j in matched]
        distribution = [
            {"label": label, "value": sum(1 for s in all_scores if low <= s < high)}
            for label, low, high in _MATCH_BUCKETS
        ]

        return {
            "has_active_resume": result["has_active_resume"],
            "active_resume_name": result["active_resume_name"],
            "total_jds": summary["total_jds"],
            "matched_count": summary["matched_count"],
            "highest": summary["highest"],
            "average": summary["average"],
            "recommended_count": summary["recommended_count"],
            "not_recommended_count": summary["not_recommended_count"],
            "top_matches": top,
            "needs_improvement": needs_improvement,
            "match_distribution": list(reversed(distribution)),
        }

    def _applications_overview(self, user_id: int) -> dict:
        """One grouped status count rolled up into the tracker's coarse groups."""
        rows = (
            self.db.query(Application.status, func.count(Application.id))
            .filter(Application.user_id == user_id)
            .group_by(Application.status)
            .all()
        )
        by_status = {status: count for status, count in rows}
        total = sum(by_status.values())

        def group(name: str) -> int:
            return sum(by_status.get(s, 0) for s in STATUS_GROUPS.get(name, []))

        responded = sum(by_status.get(s, 0) for s in RESPONSE_STATUSES)

        recent = (
            self.db.query(Application)
            .filter(Application.user_id == user_id)
            .order_by(Application.applied_date.desc(), Application.id.desc())
            .limit(5)
            .all()
        )
        recent_items = [
            {
                "id": a.id,
                "company_name": a.company_name,
                "job_title": a.job_title,
                "status": a.status,
                "applied_date": a.applied_date.isoformat() if a.applied_date else None,
                "match_score": a.match_score,
            }
            for a in recent
        ]

        return {
            "total": total,
            "applied": group("Applied"),
            "waiting": group("Waiting"),
            "assessments": group("Assessment"),
            "interviews": group("Interview"),
            "offers": group("Offer"),
            "rejected": group("Rejected"),
            "selected": group("Selected"),
            "response_rate": round(100 * responded / total) if total else 0,
            "recent": recent_items,
        }

    def _email_overview(self, user_id: int) -> dict:
        """Reuse CampaignService.progress — the exact Cold Email Overview figures."""
        progress = CampaignService(self.db).progress(user_id)
        latest = self.campaigns.history(user_id, page=1, page_size=1)[0]
        latest_campaign = None
        if latest:
            c = latest[0]
            latest_campaign = {
                "id": c.id,
                "status": c.status,
                "trigger": c.trigger,
                "attempted": c.attempted,
                "sent": c.sent,
                "failed": c.failed,
                "finished_at": c.finished_at.isoformat() if c.finished_at else None,
            }
        return {
            "total_contacts": progress["total_contacts"],
            "not_mailed": progress["pending"],
            "mailed": progress["sent"],
            "failed": progress["failed"],
            "pending": progress["pending"],
            "daily_limit": progress["daily_limit"],
            "remaining_today": progress["remaining_today"],
            "percentage": progress["percentage"],
            "latest_campaign": latest_campaign,
        }

    def _recent_items(self, user_id: int, active: Optional[Resume]) -> dict:
        latest_resume = (
            self.db.query(Resume).filter(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc()).first()
        )
        latest_ats = (
            self.db.query(ATSScoreReport).filter(ATSScoreReport.user_id == user_id)
            .order_by(ATSScoreReport.created_at.desc()).first()
        )
        latest_jd = (
            self.db.query(JobDescription).filter(JobDescription.user_id == user_id)
            .order_by(JobDescription.created_at.desc()).first()
        )
        latest_app = (
            self.db.query(Application).filter(Application.user_id == user_id)
            .order_by(Application.created_at.desc()).first()
        )
        latest_campaign_row = self.campaigns.history(user_id, page=1, page_size=1)[0]
        latest_campaign = latest_campaign_row[0] if latest_campaign_row else None

        return {
            "latest_resume": None if not latest_resume else {
                "id": latest_resume.id, "name": latest_resume.resume_name,
                "created_at": latest_resume.created_at.isoformat() if latest_resume.created_at else None,
                "path": f"/resume/{latest_resume.id}",
            },
            "latest_ats_report": None if not latest_ats else {
                "id": latest_ats.id, "score": latest_ats.score, "grade": latest_ats.grade,
                "created_at": latest_ats.created_at.isoformat() if latest_ats.created_at else None,
                "path": "/ats-checker",
            },
            "latest_job_description": None if not latest_jd else {
                "id": latest_jd.id, "company_name": latest_jd.company_name,
                "job_title": latest_jd.job_title,
                "created_at": latest_jd.created_at.isoformat() if latest_jd.created_at else None,
                "path": f"/jd-matching/{latest_jd.id}",
            },
            "latest_application": None if not latest_app else {
                "id": latest_app.id, "company_name": latest_app.company_name,
                "job_title": latest_app.job_title, "status": latest_app.status,
                "created_at": latest_app.created_at.isoformat() if latest_app.created_at else None,
                "path": "/applications",
            },
            "latest_campaign": None if not latest_campaign else {
                "id": latest_campaign.id, "status": latest_campaign.status,
                "sent": latest_campaign.sent, "failed": latest_campaign.failed,
                "created_at": latest_campaign.started_at.isoformat() if latest_campaign.started_at else None,
                "path": "/cold-emails/campaign",
            },
        }

    def _charts(self, applications: dict, ats: dict, jobs: dict, email: dict) -> dict:
        app_status = [
            {"label": "Applied", "value": applications["applied"]},
            {"label": "Waiting", "value": applications["waiting"]},
            {"label": "Assessment", "value": applications["assessments"]},
            {"label": "Interview", "value": applications["interviews"]},
            {"label": "Offer", "value": applications["offers"]},
            {"label": "Selected", "value": applications["selected"]},
            {"label": "Rejected", "value": applications["rejected"]},
        ]
        ats_trend = ats["overview"]["trend_points"]
        jd_distribution = jobs["match_distribution"]
        email_status = [
            {"label": "Sent", "value": email["mailed"]},
            {"label": "Failed", "value": email["failed"]},
            {"label": "Pending", "value": email["pending"]},
        ]
        return {
            "application_status": app_status,
            "ats_trend": ats_trend,
            "jd_match_distribution": jd_distribution,
            "email_campaign_status": email_status,
        }

    # ------------------------------------------------------------------
    # Global search (GET /api/dashboard/search)
    # ------------------------------------------------------------------
    def search(self, user_id: int, query: str) -> dict:
        term = (query or "").strip()
        if len(term) < 2:
            return {"query": term, "total": 0, "results": []}
        like = f"%{term.lower()}%"
        results: list[dict] = []

        resumes = (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id, func.lower(Resume.resume_name).like(like))
            .order_by(Resume.created_at.desc()).limit(_SEARCH_LIMIT).all()
        )
        for r in resumes:
            results.append({
                "type": "resume", "label": r.resume_name,
                "sublabel": "Resume", "path": f"/resume/{r.id}",
            })

        jds = (
            self.db.query(JobDescription)
            .filter(
                JobDescription.user_id == user_id,
                or_(
                    func.lower(JobDescription.company_name).like(like),
                    func.lower(JobDescription.job_title).like(like),
                ),
            )
            .order_by(JobDescription.created_at.desc()).limit(_SEARCH_LIMIT).all()
        )
        for j in jds:
            results.append({
                "type": "job", "label": j.job_title,
                "sublabel": j.company_name, "path": f"/jd-matching/{j.id}",
            })

        apps = (
            self.db.query(Application)
            .filter(
                Application.user_id == user_id,
                or_(
                    func.lower(Application.company_name).like(like),
                    func.lower(Application.job_title).like(like),
                ),
            )
            .order_by(Application.created_at.desc()).limit(_SEARCH_LIMIT).all()
        )
        for a in apps:
            results.append({
                "type": "application", "label": a.job_title,
                "sublabel": f"{a.company_name} · {a.status}", "path": "/applications",
            })

        contacts = (
            self.db.query(EmailContact)
            .filter(
                EmailContact.user_id == user_id,
                or_(
                    func.lower(EmailContact.name).like(like),
                    func.lower(EmailContact.company).like(like),
                    func.lower(EmailContact.email).like(like),
                ),
            )
            .order_by(EmailContact.created_at.desc()).limit(_SEARCH_LIMIT).all()
        )
        for c in contacts:
            results.append({
                "type": "contact", "label": c.name,
                "sublabel": c.company or c.email, "path": "/cold-emails",
            })

        return {"query": term, "total": len(results), "results": results}
