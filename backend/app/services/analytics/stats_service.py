"""Analytics Statistics Service (Stage 14).

Builds the four data-source sections of the analytics dashboard — ATS, JD match,
applications and cold email — as aggregates over existing rows. It reuses the
feature modules wherever they already expose the figure (``JobService`` for the
JD match summary, ``CampaignService`` for the cold-email progress) and only adds
the *historical* dimension analytics needs (distributions, per-company averages,
rates) that the dashboard's point-in-time cards don't provide.

Every section honours the shared :class:`AnalyticsFilters` so a filter change
updates all analytics at once. Read-only; scoped by ``user_id``.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import Campaign, EmailLog
from app.repositories.ats_score_report_repository import ATSScoreReportRepository
from app.repositories.campaign_repository import CampaignRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.analytics.filters import AnalyticsFilters
from app.services.campaign_service import CampaignService
from app.services.job_service import JobService, NOT_RECOMMENDED_MAX, RECOMMENDED_MIN
from app.utils.application_status import RESPONSE_STATUSES, STATUS_GROUPS

# Score buckets shared by the ATS and JD distribution charts.
_SCORE_BUCKETS = [
    ("90-100", 90, 101),
    ("80-89", 80, 90),
    ("70-79", 70, 80),
    ("60-69", 60, 70),
    ("Below 60", 0, 60),
]
# The ordered application pipeline used by the status + funnel charts.
_PIPELINE = ["Applied", "Waiting", "Assessment", "Interview", "Offer", "Selected"]
# Max companies surfaced in the company-wise match chart.
_COMPANY_LIMIT = 8
# JobService clamps page_size to 100; page through in chunks of that size.
_JOB_PAGE_SIZE = 100


def _distribution(scores: list[int]) -> list[dict]:
    """Bucket a list of 0-100 scores (returned high-to-low for display)."""
    buckets = [
        {"label": label, "value": sum(1 for s in scores if low <= s < high)}
        for label, low, high in _SCORE_BUCKETS
    ]
    return buckets


def _rate(part: int, whole: int) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


class AnalyticsStatsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeRepository(db)
        self.ats_reports = ATSScoreReportRepository(db)
        self.contacts = ContactRepository(db)
        self.campaigns = CampaignRepository(db)

    # ==================================================================
    # ATS Analytics
    # ==================================================================
    def ats(self, user_id: int, filters: AnalyticsFilters) -> dict:
        active = self.resumes.get_active(user_id)
        # All of the user's scored reports (newest first), filtered.
        reports = (
            self.db.query(ATSScoreReport)
            .filter(ATSScoreReport.user_id == user_id)
            .order_by(ATSScoreReport.created_at.desc(), ATSScoreReport.id.desc())
            .all()
        )
        reports = [
            r for r in reports
            if filters.in_date_range(r.created_at)
            and (filters.min_ats is None or r.score >= filters.min_ats)
        ]
        scores = [r.score for r in reports]

        # History/trend is drawn from the active resume's own chronology when we
        # have one, so the line reflects a single resume improving over time.
        resume_reports = [r for r in reports if active and r.resume_id == active.id]
        line_source = resume_reports if resume_reports else reports
        chrono = list(reversed(line_source))  # oldest -> newest
        history = [
            {
                "date": r.created_at.isoformat() if r.created_at else None,
                "score": r.score,
                "grade": r.grade,
            }
            for r in chrono
        ]
        current = history[-1]["score"] if history else None
        previous = history[-2]["score"] if len(history) > 1 else None
        trend = (current - previous) if (current is not None and previous is not None) else None

        return {
            "current_score": current,
            "highest_score": max(scores) if scores else None,
            "lowest_score": min(scores) if scores else None,
            "average_score": round(sum(scores) / len(scores), 1) if scores else None,
            "total_analyses": len(scores),
            "score_trend": trend,
            "grade": history[-1]["grade"] if history else None,
            "history": history,
            "distribution": _distribution(scores),
            "has_data": bool(scores),
        }

    # ==================================================================
    # JD Match Analytics
    # ==================================================================
    def jobs(self, user_id: int, filters: AnalyticsFilters) -> dict:
        matched = []
        for j in self._all_jobs(user_id):
            if not j.get("match"):
                continue
            if not filters.matches_text(j["company_name"], j["job_title"]):
                continue
            score = j["match"]["match_score"]
            if filters.min_match is not None and score < filters.min_match:
                continue
            matched.append(j)

        scores = [j["match"]["match_score"] for j in matched]
        # Reuse the app-wide thresholds (score >= 80 recommended, < 60 not) so the
        # counts line up with JD matching and the dashboard.
        recommended = sum(1 for s in scores if s >= RECOMMENDED_MIN)
        not_recommended = sum(1 for s in scores if s < NOT_RECOMMENDED_MAX)

        # Company-wise average match score (most-matched companies first).
        by_company: dict[str, list[int]] = {}
        for j in matched:
            by_company.setdefault(j["company_name"], []).append(j["match"]["match_score"])
        company_scores = sorted(
            (
                {"company": c, "average": round(sum(v) / len(v)), "count": len(v)}
                for c, v in by_company.items()
            ),
            key=lambda x: (x["count"], x["average"]),
            reverse=True,
        )[:_COMPANY_LIMIT]

        return {
            "total_analyzed": len(matched),
            "highest_score": max(scores) if scores else None,
            "lowest_score": min(scores) if scores else None,
            "average_score": round(sum(scores) / len(scores), 1) if scores else None,
            "recommended_jobs": recommended,
            "not_recommended_jobs": not_recommended,
            "distribution": _distribution(scores),
            "company_scores": company_scores,
            "has_data": bool(scores),
        }

    def _all_jobs(self, user_id: int) -> list[dict]:
        """Every JD (with its match block), reusing JobService's serialization.

        ``list_jobs`` clamps ``page_size`` to 100, so analytics pages through the
        whole list rather than assuming one big page — otherwise a user with more
        than 100 JDs would silently get partial analytics.
        """
        jobs: list[dict] = []
        service = JobService(self.db)
        page = 1
        while True:
            result = service.list_jobs(user_id, sort="score_desc", page=page, page_size=_JOB_PAGE_SIZE)
            jobs.extend(result["jobs"])
            if len(jobs) >= result["total"] or not result["jobs"]:
                return jobs
            page += 1

    # ==================================================================
    # Application Analytics
    # ==================================================================
    def applications(self, user_id: int, filters: AnalyticsFilters) -> dict:
        rows = self._filtered_applications(user_id, filters)
        total = len(rows)

        def group_count(group: str) -> int:
            members = set(STATUS_GROUPS.get(group, []))
            return sum(1 for a in rows if a.status in members)

        waiting = group_count("Waiting")
        assessments = group_count("Assessment")
        interviews = group_count("Interview")
        offers = group_count("Offer")
        selected = group_count("Selected")
        rejected = group_count("Rejected")
        withdrawn = group_count("Withdrawn")
        applied = group_count("Applied")
        responded = sum(1 for a in rows if a.status in RESPONSE_STATUSES)

        status_distribution = [
            {"label": g, "value": group_count(g)}
            for g in ["Applied", "Waiting", "Assessment", "Interview",
                      "Offer", "Selected", "Rejected", "Withdrawn", "On Hold"]
        ]

        # Interview progress funnel — how many applications currently sit at (or
        # sit beyond) each pipeline stage. Uses current status only (no history).
        pipeline_counts = {g: group_count(g) for g in _PIPELINE}
        funnel = [{"label": g, "value": pipeline_counts[g]} for g in _PIPELINE]

        return {
            "total": total,
            "applied": applied,
            "waiting": waiting,
            "assessments": assessments,
            "interviews": interviews,
            "offers": offers,
            "selected": selected,
            "rejected": rejected,
            "withdrawn": withdrawn,
            "response_rate": _rate(responded, total),
            "interview_rate": _rate(interviews, total),
            "offer_rate": _rate(offers, total),
            "selection_rate": _rate(selected, total),
            "status_distribution": status_distribution,
            "monthly": self._monthly_applications(rows),
            "funnel": funnel,
            "has_data": total > 0,
        }

    def _filtered_applications(self, user_id: int, filters: AnalyticsFilters) -> list[Application]:
        rows = (
            self.db.query(Application)
            .filter(Application.user_id == user_id)
            .order_by(Application.applied_date.asc(), Application.id.asc())
            .all()
        )
        allowed = filters.allowed_statuses()
        out = []
        for a in rows:
            if not filters.in_date_range(a.applied_date):
                continue
            if not filters.matches_text(a.company_name, a.job_title):
                continue
            if allowed is not None and a.status not in allowed:
                continue
            out.append(a)
        return out

    @staticmethod
    def _monthly_applications(rows: list[Application]) -> list[dict]:
        counts: dict[str, int] = {}
        for a in rows:
            if not a.applied_date:
                continue
            key = f"{a.applied_date.year:04d}-{a.applied_date.month:02d}"
            counts[key] = counts.get(key, 0) + 1
        return [{"label": k, "value": counts[k]} for k in sorted(counts)]

    # ==================================================================
    # Cold Email Analytics
    # ==================================================================
    def emails(self, user_id: int, filters: AnalyticsFilters) -> dict:
        # Contact-level figures reuse the Stage-12 progress summary.
        progress = CampaignService(self.db).progress(user_id)

        logs = (
            self.db.query(EmailLog)
            .filter(EmailLog.user_id == user_id)
            .order_by(EmailLog.sent_at.asc(), EmailLog.id.asc())
            .all()
        )
        logs = [l for l in logs if filters.in_date_range(l.sent_at)]
        sent = sum(1 for l in logs if l.status == "sent")
        failed = sum(1 for l in logs if l.status == "failed")
        attempted = sent + failed

        retry_runs = (
            self.db.query(Campaign)
            .filter(Campaign.user_id == user_id, Campaign.trigger == "retry")
            .count()
        )

        return {
            "total_contacts": progress["total_contacts"],
            "emails_sent": sent,
            "emails_failed": failed,
            "pending_emails": progress["pending"],
            "retry_count": retry_runs,
            "success_rate": _rate(sent, attempted),
            "failure_rate": _rate(failed, attempted),
            "daily_sent": self._daily_emails(logs),
            "status_distribution": [
                {"label": "Sent", "value": sent},
                {"label": "Failed", "value": failed},
                {"label": "Pending", "value": progress["pending"]},
            ],
            "has_data": attempted > 0 or progress["total_contacts"] > 0,
        }

    @staticmethod
    def _daily_emails(logs: list[EmailLog]) -> list[dict]:
        counts: dict[str, dict] = {}
        for l in logs:
            if not l.sent_at:
                continue
            key = l.sent_at.date().isoformat()
            bucket = counts.setdefault(key, {"sent": 0, "failed": 0})
            bucket["sent" if l.status == "sent" else "failed"] += 1
        return [
            {"label": k, "value": counts[k]["sent"], "failed": counts[k]["failed"]}
            for k in sorted(counts)
        ]
