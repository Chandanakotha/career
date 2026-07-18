"""Filter Service (Stage 10).

Turns filter inputs (status group, company, job title, date range) into a list of
SQLAlchemy conditions. Filters combine (AND) and are applied in the database.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func

from app.models.application import Application
from app.utils.application_status import statuses_for_group


class ApplicationFilterService:
    def conditions(
        self,
        status_group: str | None = None,
        company: str | None = None,
        job_title: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list:
        conds: list = []

        statuses = statuses_for_group(status_group) if status_group else None
        if statuses is not None:
            conds.append(Application.status.in_(statuses))

        if company and company.strip():
            conds.append(func.lower(Application.company_name).like(f"%{company.strip().lower()}%"))

        if job_title and job_title.strip():
            conds.append(func.lower(Application.job_title).like(f"%{job_title.strip().lower()}%"))

        if date_from is not None:
            conds.append(Application.applied_date >= date_from)
        if date_to is not None:
            conds.append(Application.applied_date <= date_to)

        return conds
