"""Recent Activity Service (Stage 13 — Dashboard).

The project has no dedicated activity/audit table, so this service *derives* a
"recent activity" feed from the timestamps already recorded on existing records
(resumes, ATS reports, job descriptions, applications, contacts, campaigns). It
reads a small, capped number of the newest rows from each source, turns them into
uniform activity events, then merges and sorts newest-first.

It aggregates existing data only — it never writes, and it introduces no new
business logic.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import Campaign
from app.models.email_contact import EmailContact
from app.models.job_description import JobDescription
from app.models.resume import Resume

# How many rows to pull from each source before merging.
_PER_SOURCE = 5


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


class RecentActivityService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build(self, user_id: int, limit: int = 12) -> list[dict]:
        events: list[dict] = []
        events += self._resumes(user_id)
        events += self._ats_reports(user_id)
        events += self._job_descriptions(user_id)
        events += self._applications(user_id)
        events += self._contacts(user_id)
        events += self._campaigns(user_id)

        # Sort newest-first; rows with no timestamp sink to the bottom.
        events.sort(key=lambda e: e["timestamp"] or "", reverse=True)
        return events[: max(1, limit)]

    # ------------------------------------------------------------------
    # Per-source event builders
    # ------------------------------------------------------------------
    def _resumes(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        return [
            {
                "type": "resume_uploaded",
                "title": "Resume Uploaded",
                "description": r.resume_name,
                "timestamp": _iso(r.created_at),
                "entity_id": r.id,
            }
            for r in rows
        ]

    def _ats_reports(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(ATSScoreReport)
            .filter(ATSScoreReport.user_id == user_id)
            .order_by(ATSScoreReport.created_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        return [
            {
                "type": "ats_completed",
                "title": "ATS Analysis Completed",
                "description": f"Scored {r.score}% ({r.grade})",
                "timestamp": _iso(r.created_at),
                "entity_id": r.resume_id,
            }
            for r in rows
        ]

    def _job_descriptions(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(JobDescription)
            .filter(JobDescription.user_id == user_id)
            .order_by(JobDescription.created_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        return [
            {
                "type": "jd_uploaded",
                "title": "Job Description Uploaded",
                "description": f"{j.job_title} at {j.company_name}",
                "timestamp": _iso(j.created_at),
                "entity_id": j.id,
            }
            for j in rows
        ]

    def _applications(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(Application)
            .filter(Application.user_id == user_id)
            .order_by(Application.updated_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        events: list[dict] = []
        for a in rows:
            # A meaningfully-later update than creation reads as a status change.
            updated = a.updated_at and a.created_at and (
                (a.updated_at - a.created_at).total_seconds() > 1
            )
            if updated:
                events.append({
                    "type": "status_updated",
                    "title": "Application Status Updated",
                    "description": f"{a.job_title} at {a.company_name} — {a.status}",
                    "timestamp": _iso(a.updated_at),
                    "entity_id": a.id,
                })
            else:
                events.append({
                    "type": "application_added",
                    "title": "Application Added",
                    "description": f"{a.job_title} at {a.company_name}",
                    "timestamp": _iso(a.created_at),
                    "entity_id": a.id,
                })
        return events

    def _contacts(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id)
            .order_by(EmailContact.created_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        return [
            {
                "type": "contact_imported",
                "title": "Contact Imported",
                "description": c.name + (f" · {c.company}" if c.company else ""),
                "timestamp": _iso(c.created_at),
                "entity_id": c.id,
            }
            for c in rows
        ]

    def _campaigns(self, user_id: int) -> list[dict]:
        rows = (
            self.db.query(Campaign)
            .filter(Campaign.user_id == user_id)
            .order_by(Campaign.started_at.desc())
            .limit(_PER_SOURCE)
            .all()
        )
        events: list[dict] = []
        for c in rows:
            completed = c.status in ("completed", "stopped")
            events.append({
                "type": "campaign_completed" if completed else "emails_sent",
                "title": "Campaign Completed" if completed else "Emails Sent",
                "description": f"{c.sent} sent · {c.failed} failed",
                "timestamp": _iso(c.finished_at or c.started_at),
                "entity_id": c.id,
            })
        return events
