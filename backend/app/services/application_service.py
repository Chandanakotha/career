"""Application Service (Stage 9 apply/unapply + Stage 10 tracker).

Orchestrates job-application management:
  * mark/unmark applied (Stage 9) — idempotent, snapshots the match evidence
  * list with server-side search + filter + sort + pagination and summary cards
  * get / update (job link, notes, company, title) / update status / delete

Ownership is validated on every operation. Scoring/matching are not re-run here —
the match score is snapshotted at apply time and reused.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.job_description import JobDescription
from app.repositories.application_repository import ApplicationRepository
from app.repositories.jd_match_repository import JDMatchRepository
from app.repositories.job_repository import JobRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.application_filter_service import ApplicationFilterService
from app.services.application_search_service import ApplicationSearchService
from app.services.resume_service import ResumeService, ResumeServiceError
from app.services.status_update_service import StatusUpdateService
from app.utils.application_status import DEFAULT_STATUS


class ApplicationService:
    def __init__(self, db: Session, today: date | None = None) -> None:
        self.db = db
        self.repo = ApplicationRepository(db)
        self.jobs = JobRepository(db)
        self.matches = JDMatchRepository(db)
        self.resumes = ResumeService(db)
        self.search = ApplicationSearchService()
        self.filters = ApplicationFilterService()
        self.status = StatusUpdateService()
        self._today = today or date.today()

    def _default_status(self, user_id: int) -> str:
        """The status a new application starts in (Stage 15 preference)."""
        prefs = SettingsRepository(self.db).get(user_id)
        return prefs.default_application_status if prefs else DEFAULT_STATUS

    # ------------------------------------------------------------------
    # Stage 9 — apply / unapply
    # ------------------------------------------------------------------
    def _get_jd(self, user_id: int, jd_id: int) -> JobDescription:
        jd = self.jobs.get_by_id(jd_id, user_id)
        if jd is None:
            raise ResumeServiceError(404, "Job description not found.")
        return jd

    def is_applied(self, user_id: int, jd_id: int) -> bool:
        return self.repo.get_by_jd(user_id, jd_id) is not None

    def get_for_jd(self, user_id: int, jd_id: int) -> Application | None:
        return self.repo.get_by_jd(user_id, jd_id)

    def mark_applied(self, user_id: int, jd_id: int) -> Application:
        jd = self._get_jd(user_id, jd_id)
        existing = self.repo.get_by_jd(user_id, jd_id)
        if existing is not None:
            return existing  # idempotent — never duplicate

        # Snapshot the match evidence for the active resume, if available.
        match_score = None
        recommendation = None
        active = self.resumes.repo.get_active(user_id)
        if active is not None:
            match = self.matches.get(active.id, jd.id)
            if match is not None:
                match_score = match.match_score
                recommendation = match.recommendation

        app = self.repo.create(
            user_id=user_id,
            jd_id=jd.id,
            company_name=(jd.company_name or "") if jd.company_name != "Unknown Company" else "",
            job_title=(jd.job_title or "") if jd.job_title != "Untitled Role" else "",
            applied_date=self._today,
            status=self._default_status(user_id),
            match_score=match_score,
            recommendation=recommendation,
        )
        self.repo.commit()
        self.repo.refresh(app)
        return app

    def unmark_applied(self, user_id: int, jd_id: int) -> None:
        self._get_jd(user_id, jd_id)  # ownership check -> clear 404
        existing = self.repo.get_by_jd(user_id, jd_id)
        if existing is not None:
            self.repo.delete(existing)
            self.repo.commit()

    # ------------------------------------------------------------------
    # Stage 10 — tracker
    # ------------------------------------------------------------------
    def get_or_404(self, user_id: int, app_id: int) -> Application:
        app = self.repo.get_by_id(user_id, app_id)
        if app is None:
            raise ResumeServiceError(404, "Application not found.")
        return app

    def list(
        self,
        user_id: int,
        search: Optional[str] = None,
        status_group: Optional[str] = None,
        company: Optional[str] = None,
        job_title: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        sort: str = "newest",
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        conditions = self.filters.conditions(
            status_group=status_group, company=company, job_title=job_title,
            date_from=date_from, date_to=date_to,
        )
        search_cond = self.search.condition(search)
        if search_cond is not None:
            conditions.append(search_cond)

        rows, total = self.repo.paginate(user_id, conditions, sort, page, page_size)
        return {
            "total": total,
            "page": max(1, page),
            "page_size": page_size,
            "summary": self.repo.summary(user_id),
            "applications": [self.serialize(a) for a in rows],
        }

    def get(self, user_id: int, app_id: int) -> dict:
        return self.serialize(self.get_or_404(user_id, app_id))

    def update(self, user_id: int, app_id: int, fields: dict) -> dict:
        app = self.get_or_404(user_id, app_id)
        if "status" in fields and fields["status"] is not None:
            self.status.apply(app, fields["status"])
        for key in ("job_link", "notes", "company_name", "job_title"):
            if key in fields and fields[key] is not None:
                setattr(app, key, fields[key])
        self.repo.commit()
        self.repo.refresh(app)
        return self.serialize(app)

    def update_status(self, user_id: int, app_id: int, status: str) -> dict:
        app = self.get_or_404(user_id, app_id)
        self.status.apply(app, status)
        self.repo.commit()
        self.repo.refresh(app)
        return self.serialize(app)

    def delete(self, user_id: int, app_id: int) -> None:
        app = self.get_or_404(user_id, app_id)
        self.repo.delete(app)
        self.repo.commit()

    # ------------------------------------------------------------------
    def serialize(self, app: Application) -> dict:
        return {
            "id": app.id,
            "jd_id": app.jd_id,
            "company_name": app.company_name,
            "job_title": app.job_title,
            "applied_date": app.applied_date.isoformat() if app.applied_date else None,
            "status": app.status,
            "job_link": app.job_link,
            "notes": app.notes,
            "match_score": app.match_score,
            "recommendation": app.recommendation,
            "updated_at": app.updated_at.isoformat() if app.updated_at else None,
        }
