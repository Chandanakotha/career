"""Analytics filters (Stage 14).

A single, validated description of the filters the analytics dashboard supports.
The same :class:`AnalyticsFilters` instance is threaded through every section so
one filter change updates all analytics consistently.

Filters are intentionally *tolerant*: bad input (an unparseable date, an unknown
status, ``min_ats`` above 100) is dropped rather than raising, so a malformed
query degrades to "no filter" instead of a 400. The one hard rule — a start date
later than the end date — is reported so the caller can surface it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

from app.services.resume_service import ResumeServiceError
from app.utils.application_status import statuses_for_group, VALID_STATUSES

# Email statuses mirror the contact taxonomy (Stage 11).
_EMAIL_STATUSES = {"Not Mailed", "Mailed", "Failed", "Invalid Email"}


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError:
            return None


def _clamp_score(value: Optional[int]) -> Optional[int]:
    if value is None:
        return None
    try:
        value = int(value)
    except (TypeError, ValueError):
        return None
    if value < 0 or value > 100:
        return None
    return value


@dataclass
class AnalyticsFilters:
    """Parsed, validated analytics filters (all optional)."""

    start_date: Optional[date] = None
    end_date: Optional[date] = None
    company: Optional[str] = None
    job_title: Optional[str] = None
    status: Optional[str] = None          # a status group ("Interview") or exact status
    min_match: Optional[int] = None       # JD match score floor (0-100)
    min_ats: Optional[int] = None         # ATS score floor (0-100)
    email_status: Optional[str] = None    # Mailed | Failed | Not Mailed | Invalid Email

    # ------------------------------------------------------------------
    @classmethod
    def from_query(
        cls,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        company: Optional[str] = None,
        job_title: Optional[str] = None,
        status: Optional[str] = None,
        min_match: Optional[int] = None,
        min_ats: Optional[int] = None,
        email_status: Optional[str] = None,
    ) -> "AnalyticsFilters":
        start = _parse_date(start_date)
        end = _parse_date(end_date)
        if start and end and start > end:
            raise ResumeServiceError(400, "Invalid filter: start date is after end date.")

        def clean(text: Optional[str]) -> Optional[str]:
            text = (text or "").strip()
            return text or None

        status = clean(status)
        if status and status.lower() == "all":
            status = None

        email_status = clean(email_status)
        if email_status and email_status not in _EMAIL_STATUSES:
            email_status = None

        return cls(
            start_date=start,
            end_date=end,
            company=clean(company),
            job_title=clean(job_title),
            status=status,
            min_match=_clamp_score(min_match),
            min_ats=_clamp_score(min_ats),
            email_status=email_status,
        )

    # ------------------------------------------------------------------
    # Predicates reused by every section (kept in Python so bucketing stays
    # DB-agnostic across SQLite/Postgres).
    # ------------------------------------------------------------------
    @property
    def active(self) -> bool:
        return any(
            v is not None for v in (
                self.start_date, self.end_date, self.company, self.job_title,
                self.status, self.min_match, self.min_ats, self.email_status,
            )
        )

    def in_date_range(self, when: Optional[datetime | date]) -> bool:
        """True when ``when`` falls inside [start, end] (open-ended if unset)."""
        if when is None:
            # No timestamp -> only excluded when a date bound is actually set.
            return self.start_date is None and self.end_date is None
        day = when.date() if isinstance(when, datetime) else when
        if self.start_date and day < self.start_date:
            return False
        if self.end_date and day > self.end_date:
            return False
        return True

    def matches_text(self, company: Optional[str], job_title: Optional[str]) -> bool:
        if self.company and self.company.lower() not in (company or "").lower():
            return False
        if self.job_title and self.job_title.lower() not in (job_title or "").lower():
            return False
        return True

    def allowed_statuses(self) -> Optional[set[str]]:
        """Concrete application statuses this filter permits, or None for 'any'."""
        if not self.status:
            return None
        group = statuses_for_group(self.status)
        if group:
            return set(group)
        if self.status in VALID_STATUSES:
            return {self.status}
        return None

    def as_dict(self) -> dict:
        """Echo the applied filters back to the client (for UI state)."""
        return {
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "company": self.company,
            "job_title": self.job_title,
            "status": self.status,
            "min_match": self.min_match,
            "min_ats": self.min_ats,
            "email_status": self.email_status,
            "active": self.active,
        }
