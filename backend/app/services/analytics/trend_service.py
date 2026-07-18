"""Trend Service (Stage 14).

Turns the user's timestamped rows (ATS scores, applications, cold-email sends)
into time-bucketed series the frontend can plot, switchable between daily /
weekly / monthly / yearly. Bucketing is done in Python so it behaves identically
on SQLite and Postgres. Read-only; scoped by ``user_id`` and filtered by the
shared date range.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import EmailLog
from app.services.analytics.filters import AnalyticsFilters

PERIODS = ("daily", "weekly", "monthly", "yearly")
DEFAULT_PERIOD = "monthly"


def _bucket_key(when: date, period: str) -> str:
    if period == "daily":
        return when.isoformat()
    if period == "weekly":
        iso_year, iso_week, _ = when.isocalendar()
        return f"{iso_year:04d}-W{iso_week:02d}"
    if period == "yearly":
        return f"{when.year:04d}"
    # monthly (default)
    return f"{when.year:04d}-{when.month:02d}"


def _as_date(value) -> date | None:
    if value is None:
        return None
    return value.date() if isinstance(value, datetime) else value


class TrendService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build(self, user_id: int, filters: AnalyticsFilters, period: str = DEFAULT_PERIOD) -> dict:
        period = period if period in PERIODS else DEFAULT_PERIOD

        ats_scores = self._ats_trend(user_id, filters, period)
        applications = self._applications_trend(user_id, filters, period)
        emails = self._emails_trend(user_id, filters, period)

        return {
            "period": period,
            "available_periods": list(PERIODS),
            "ats_scores": ats_scores,
            "applications": applications,
            "emails_sent": emails,
            "has_data": bool(ats_scores or applications or emails),
        }

    # ------------------------------------------------------------------
    def _ats_trend(self, user_id: int, filters: AnalyticsFilters, period: str) -> list[dict]:
        rows = (
            self.db.query(ATSScoreReport.created_at, ATSScoreReport.score)
            .filter(ATSScoreReport.user_id == user_id)
            .all()
        )
        buckets: dict[str, list[int]] = {}
        for created_at, score in rows:
            day = _as_date(created_at)
            if day is None or not filters.in_date_range(day):
                continue
            buckets.setdefault(_bucket_key(day, period), []).append(score)
        # Average score per bucket (rounded) — the ATS quality over time.
        return [
            {"label": k, "value": round(sum(v) / len(v), 1), "count": len(v)}
            for k, v in sorted(buckets.items())
        ]

    def _applications_trend(self, user_id: int, filters: AnalyticsFilters, period: str) -> list[dict]:
        rows = (
            self.db.query(Application.applied_date)
            .filter(Application.user_id == user_id)
            .all()
        )
        buckets: dict[str, int] = {}
        for (applied_date,) in rows:
            day = _as_date(applied_date)
            if day is None or not filters.in_date_range(day):
                continue
            key = _bucket_key(day, period)
            buckets[key] = buckets.get(key, 0) + 1
        return [{"label": k, "value": v} for k, v in sorted(buckets.items())]

    def _emails_trend(self, user_id: int, filters: AnalyticsFilters, period: str) -> list[dict]:
        rows = (
            self.db.query(EmailLog.sent_at, EmailLog.status)
            .filter(EmailLog.user_id == user_id)
            .all()
        )
        buckets: dict[str, dict] = {}
        for sent_at, status in rows:
            day = _as_date(sent_at)
            if day is None or not filters.in_date_range(day):
                continue
            bucket = buckets.setdefault(_bucket_key(day, period), {"sent": 0, "failed": 0})
            bucket["sent" if status == "sent" else "failed"] += 1
        return [
            {"label": k, "value": v["sent"], "failed": v["failed"]}
            for k, v in sorted(buckets.items())
        ]
