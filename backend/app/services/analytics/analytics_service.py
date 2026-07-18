"""Analytics Service (Stage 14) — aggregation & orchestration.

The single entry point behind the ``/api/analytics`` endpoints. Like the Stage-13
dashboard, it owns no feature logic: it composes the analytics sections that the
sub-services produce —

  * ATS / JD / applications / emails sections -> :class:`AnalyticsStatsService`
  * time-bucketed trends                       -> :class:`TrendService`
  * insights & recommendations                 -> :class:`InsightService`
  * CSV / XLSX / PDF export                     -> :class:`AnalyticsExportService`

adds the cross-section **Overall Performance** roll-up and the **Comparison**
views, and threads the shared :class:`AnalyticsFilters` through everything so one
filter change updates all analytics. Everything is scoped by ``user_id`` (users
only ever see their own analytics) and read-only.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_score_report import ATSScoreReport
from app.repositories.ats_score_report_repository import ATSScoreReportRepository
from app.repositories.campaign_repository import CampaignRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.analytics.export_service import AnalyticsExportService
from app.services.analytics.filters import AnalyticsFilters
from app.services.analytics.insight_service import InsightService
from app.services.analytics.stats_service import AnalyticsStatsService
from app.services.analytics.trend_service import DEFAULT_PERIOD, TrendService
from app.models.user import User
from app.utils.application_status import STATUS_GROUPS

# Statuses that mean an application reached (or passed) the interview stage.
_REACHED_INTERVIEW = set(
    STATUS_GROUPS["Interview"] + STATUS_GROUPS["Offer"] + STATUS_GROUPS["Selected"]
)


class AnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.stats = AnalyticsStatsService(db)
        self.trends = TrendService(db)
        self.insights_service = InsightService()
        self.exporter = AnalyticsExportService()
        self.resumes = ResumeRepository(db)
        self.ats_reports = ATSScoreReportRepository(db)
        self.campaigns = CampaignRepository(db)

    # ==================================================================
    # Full payload (GET /api/analytics)
    # ==================================================================
    def overview(self, user_id: int, filters: AnalyticsFilters, period: str = DEFAULT_PERIOD) -> dict:
        ats = self.stats.ats(user_id, filters)
        jobs = self.stats.jobs(user_id, filters)
        applications = self.stats.applications(user_id, filters)
        emails = self.stats.emails(user_id, filters)
        performance = self._performance(ats, jobs, applications, emails)
        trends = self.trends.build(user_id, filters, period)
        evidence = {"higher_match_better_interview": self._match_helps_interview(user_id, filters)}
        derived = self.insights_service.build(
            ats=ats, jobs=jobs, applications=applications, emails=emails, evidence=evidence,
        )

        return {
            "user": self._user_block(user_id),
            "filters": filters.as_dict(),
            "ats": ats,
            "jobs": jobs,
            "applications": applications,
            "emails": emails,
            "performance": performance,
            "trends": trends,
            "insights": derived["insights"],
            "recommendations": derived["recommendations"],
            "comparison": self.comparison(user_id),
            "generated_at": datetime.utcnow().isoformat(),
        }

    # ---- Section endpoints -------------------------------------------
    def ats(self, user_id: int, filters: AnalyticsFilters) -> dict:
        return self.stats.ats(user_id, filters)

    def jobs(self, user_id: int, filters: AnalyticsFilters) -> dict:
        return self.stats.jobs(user_id, filters)

    def applications(self, user_id: int, filters: AnalyticsFilters) -> dict:
        return self.stats.applications(user_id, filters)

    def emails(self, user_id: int, filters: AnalyticsFilters) -> dict:
        return self.stats.emails(user_id, filters)

    def trends_section(self, user_id: int, filters: AnalyticsFilters, period: str) -> dict:
        return self.trends.build(user_id, filters, period)

    def insights(self, user_id: int, filters: AnalyticsFilters) -> dict:
        ats = self.stats.ats(user_id, filters)
        jobs = self.stats.jobs(user_id, filters)
        applications = self.stats.applications(user_id, filters)
        emails = self.stats.emails(user_id, filters)
        evidence = {"higher_match_better_interview": self._match_helps_interview(user_id, filters)}
        return self.insights_service.build(
            ats=ats, jobs=jobs, applications=applications, emails=emails, evidence=evidence,
        )

    # ==================================================================
    # Overall Performance — a cross-section roll-up + a 0-100 health score.
    # ==================================================================
    def _performance(self, ats: dict, jobs: dict, applications: dict, emails: dict) -> dict:
        components: list[tuple[str, float]] = []
        if ats.get("average_score") is not None:
            components.append(("ats", float(ats["average_score"])))
        if jobs.get("average_score") is not None:
            components.append(("match", float(jobs["average_score"])))
        if applications.get("total", 0) > 0:
            components.append(("response", float(applications["response_rate"])))
        attempted = emails.get("emails_sent", 0) + emails.get("emails_failed", 0)
        if attempted > 0:
            components.append(("email", float(emails["success_rate"])))

        health = round(sum(v for _, v in components) / len(components), 1) if components else None
        return {
            "health_score": health,
            "components": [{"key": k, "value": round(v, 1)} for k, v in components],
            "totals": {
                "ats_analyses": ats.get("total_analyses", 0),
                "jobs_analyzed": jobs.get("total_analyzed", 0),
                "applications": applications.get("total", 0),
                "emails_sent": emails.get("emails_sent", 0),
            },
            "rates": {
                "response_rate": applications.get("response_rate", 0),
                "interview_rate": applications.get("interview_rate", 0),
                "offer_rate": applications.get("offer_rate", 0),
                "selection_rate": applications.get("selection_rate", 0),
                "email_success_rate": emails.get("success_rate", 0),
            },
            "has_data": bool(components),
        }

    def _match_helps_interview(self, user_id: int, filters: AnalyticsFilters) -> bool:
        """True when interviewed applications have a higher average match score.

        Evidence-based: computed only from applications that carry a snapshot
        match score. Requires at least two interviewed applications and a clear
        (>=3 point) gap to avoid over-claiming on noise.
        """
        rows = (
            self.db.query(Application.status, Application.match_score)
            .filter(Application.user_id == user_id, Application.match_score.isnot(None))
            .all()
        )
        interviewed = [m for s, m in rows if s in _REACHED_INTERVIEW]
        others = [m for s, m in rows if s not in _REACHED_INTERVIEW]
        if len(interviewed) < 2 or not others:
            return False
        return (sum(interviewed) / len(interviewed)) >= (sum(others) / len(others)) + 3

    # ==================================================================
    # Comparison views
    # ==================================================================
    def comparison(self, user_id: int) -> dict:
        return {
            "ats": self._compare_ats(user_id),
            "resume": self._compare_resume(user_id),
            "applications": self._compare_application_growth(user_id),
            "email": self._compare_email(user_id),
        }

    def _compare_ats(self, user_id: int) -> dict:
        active = self.resumes.get_active(user_id)
        history = self.ats_reports.list_for_resume(user_id, active.id) if active else []
        current = history[0] if history else None
        previous = history[1] if len(history) > 1 else None
        return {
            "current": current.score if current else None,
            "previous": previous.score if previous else None,
            "change": (current.score - previous.score) if (current and previous) else None,
            "current_date": current.created_at.isoformat() if current and current.created_at else None,
            "previous_date": previous.created_at.isoformat() if previous and previous.created_at else None,
        }

    def _compare_resume(self, user_id: int) -> dict:
        """Compare the active resume's best ATS score with the next resume's."""
        resumes = self.resumes.list_for_user(user_id)  # newest first
        active = self.resumes.get_active(user_id)
        ordered = ([active] + [r for r in resumes if not active or r.id != active.id]) if active else resumes

        def best_score(resume) -> int | None:
            if resume is None:
                return None
            latest = self.ats_reports.get_latest(user_id, resume.id)
            return latest.score if latest else None

        current_resume = ordered[0] if ordered else None
        previous_resume = ordered[1] if len(ordered) > 1 else None
        current_score = best_score(current_resume)
        previous_score = best_score(previous_resume)
        return {
            "current_resume": current_resume.resume_name if current_resume else None,
            "previous_resume": previous_resume.resume_name if previous_resume else None,
            "current_score": current_score,
            "previous_score": previous_score,
            "change": (current_score - previous_score)
            if (current_score is not None and previous_score is not None) else None,
        }

    def _compare_application_growth(self, user_id: int) -> dict:
        """This calendar month's applications vs last month's."""
        rows = (
            self.db.query(Application.applied_date)
            .filter(Application.user_id == user_id)
            .all()
        )
        now = datetime.utcnow().date()
        this_year, this_month = now.year, now.month
        prev_year, prev_month = (this_year - 1, 12) if this_month == 1 else (this_year, this_month - 1)

        this_count = prev_count = 0
        for (applied_date,) in rows:
            if applied_date is None:
                continue
            if applied_date.year == this_year and applied_date.month == this_month:
                this_count += 1
            elif applied_date.year == prev_year and applied_date.month == prev_month:
                prev_count += 1

        change = this_count - prev_count
        growth_pct = round(100 * change / prev_count, 1) if prev_count else None
        return {
            "current_month": this_count,
            "previous_month": prev_count,
            "change": change,
            "growth_pct": growth_pct,
        }

    def _compare_email(self, user_id: int) -> dict:
        """Latest completed campaign vs the one before it."""
        history, _ = self.campaigns.history(user_id, page=1, page_size=2)

        def brief(c) -> dict | None:
            if c is None:
                return None
            attempted = c.attempted or 0
            return {
                "id": c.id,
                "sent": c.sent,
                "failed": c.failed,
                "attempted": attempted,
                "success_rate": round(100 * c.sent / attempted, 1) if attempted else 0.0,
                "trigger": c.trigger,
                "finished_at": c.finished_at.isoformat() if c.finished_at else None,
            }

        current = history[0] if history else None
        previous = history[1] if len(history) > 1 else None
        cur = brief(current)
        prev = brief(previous)
        change = None
        if cur and prev:
            change = round(cur["success_rate"] - prev["success_rate"], 1)
        return {"current": cur, "previous": prev, "success_rate_change": change}

    # ==================================================================
    # Export
    # ==================================================================
    def export(self, user_id: int, filters: AnalyticsFilters, fmt: str) -> tuple[bytes, str, str]:
        payload = self.overview(user_id, filters)
        return self.exporter.export(payload, fmt)

    # ------------------------------------------------------------------
    def _user_block(self, user_id: int) -> dict:
        user = self.db.query(User).filter(User.id == user_id).first()
        if user is None:
            return {}
        return {
            "full_name": user.full_name,
            "email": user.email,
            "member_since": user.created_at.isoformat() if user.created_at else None,
        }
