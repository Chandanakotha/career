"""Search Service (Stage 10).

Builds a case-insensitive, partial-match search condition over an application's
company, job title, status and applied date. Returns SQLAlchemy clauses so the
repository can apply it in the database (efficient for large lists).
"""

from __future__ import annotations

from sqlalchemy import String, cast, func, or_

from app.models.application import Application


class ApplicationSearchService:
    def condition(self, term: str | None):
        """Return a single OR'd search clause, or None when there's no term."""
        term = (term or "").strip().lower()
        if not term:
            return None
        like = f"%{term}%"
        return or_(
            func.lower(Application.company_name).like(like),
            func.lower(Application.job_title).like(like),
            func.lower(Application.status).like(like),
            func.lower(cast(Application.applied_date, String)).like(like),
        )
