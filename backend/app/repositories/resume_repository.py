"""Data-access layer for resumes.

This layer only knows how to read/write ``Resume`` rows. It contains no business
rules (validation, storage, single-active enforcement) — those live in the
service layer. Every query is scoped by ``user_id`` so callers cannot accidentally
reach another user's data.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.resume import Resume

# Display orders offered by the Stage 15 "default resume display order" setting.
# Ties break on id so the order is stable between calls.
_SORTS = {
    "newest": lambda: (Resume.created_at.desc(), Resume.id.desc()),
    "oldest": lambda: (Resume.created_at.asc(), Resume.id.asc()),
    "name_az": lambda: (func.lower(Resume.resume_name).asc(), Resume.id.desc()),
    "name_za": lambda: (func.lower(Resume.resume_name).desc(), Resume.id.desc()),
}


class ResumeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------- reads ----------
    def get_by_id(self, resume_id: int, user_id: int) -> Optional[Resume]:
        """Return the resume owned by ``user_id`` with this id, or None."""
        return (
            self.db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user_id)
            .first()
        )

    def list_for_user(
        self, user_id: int, search: Optional[str] = None, sort: Optional[str] = None
    ) -> list[Resume]:
        """Return a user's resumes, optionally filtered by a search term.

        Search matches resume name or file type case-insensitively. ``sort``
        accepts the user's display-order preference (Stage 15) and falls back to
        newest-first, which is what every caller relied on before it existed.
        """
        query = self.db.query(Resume).filter(Resume.user_id == user_id)
        if search:
            term = f"%{search.strip().lower()}%"
            query = query.filter(
                func.lower(Resume.resume_name).like(term)
                | func.lower(Resume.file_type).like(term)
            )
        order = _SORTS.get(sort or "newest", _SORTS["newest"])()
        return query.order_by(*order).all()

    def get_active(self, user_id: int) -> Optional[Resume]:
        return (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id, Resume.is_active.is_(True))
            .first()
        )

    def name_exists(self, user_id: int, resume_name: str, exclude_id: Optional[int] = None) -> bool:
        """True if the user already has a resume with this (case-insensitive) name."""
        query = self.db.query(Resume.id).filter(
            Resume.user_id == user_id,
            func.lower(Resume.resume_name) == resume_name.strip().lower(),
        )
        if exclude_id is not None:
            query = query.filter(Resume.id != exclude_id)
        return self.db.query(query.exists()).scalar()

    def count_for_user(self, user_id: int) -> int:
        return self.db.query(Resume).filter(Resume.user_id == user_id).count()

    # ---------- writes ----------
    def create(self, **fields) -> Resume:
        resume = Resume(**fields)
        self.db.add(resume)
        self.db.flush()  # assign PK without committing the surrounding transaction
        return resume

    def deactivate_all(self, user_id: int, exclude_id: Optional[int] = None) -> None:
        """Set is_active=False for all of the user's resumes (optionally excluding one)."""
        query = self.db.query(Resume).filter(
            Resume.user_id == user_id, Resume.is_active.is_(True)
        )
        if exclude_id is not None:
            query = query.filter(Resume.id != exclude_id)
        query.update({Resume.is_active: False}, synchronize_session=False)

    def delete(self, resume: Resume) -> None:
        self.db.delete(resume)

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, resume: Resume) -> None:
        self.db.refresh(resume)
