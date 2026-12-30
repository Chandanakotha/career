"""Data-access layer for job descriptions. Every query is scoped by ``user_id``."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.job_description import JobDescription


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, **fields) -> JobDescription:
        jd = JobDescription(**fields)
        self.db.add(jd)
        self.db.flush()
        return jd

    def get_by_id(self, jd_id: int, user_id: int) -> Optional[JobDescription]:
        return (
            self.db.query(JobDescription)
            .filter(JobDescription.id == jd_id, JobDescription.user_id == user_id)
            .first()
        )

    def list_for_user(self, user_id: int) -> list[JobDescription]:
        return (
            self.db.query(JobDescription)
            .filter(JobDescription.user_id == user_id)
            .order_by(JobDescription.created_at.desc(), JobDescription.id.desc())
            .all()
        )

    def find_duplicate(self, user_id: int, company_name: str, job_title: str) -> Optional[JobDescription]:
        """Return an existing JD with the same company + title (case-insensitive)."""
        from sqlalchemy import func
        return (
            self.db.query(JobDescription)
            .filter(
                JobDescription.user_id == user_id,
                func.lower(JobDescription.company_name) == company_name.strip().lower(),
                func.lower(JobDescription.job_title) == job_title.strip().lower(),
            )
            .first()
        )

    def delete(self, jd: JobDescription) -> None:
        self.db.delete(jd)

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, jd: JobDescription) -> None:
        self.db.refresh(jd)
