"""Data-access layer for resume<->JD matches (one row per resume + JD)."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.jd_match import JDMatch


class JDMatchRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, resume_id: int, jd_id: int) -> Optional[JDMatch]:
        return (
            self.db.query(JDMatch)
            .filter(JDMatch.resume_id == resume_id, JDMatch.jd_id == jd_id)
            .first()
        )

    def upsert(self, resume_id: int, jd_id: int, **fields) -> JDMatch:
        """Create or update the match for a (resume, jd) pair."""
        existing = self.get(resume_id, jd_id)
        if existing is not None:
            for key, value in fields.items():
                setattr(existing, key, value)
            self.db.flush()
            return existing
        row = JDMatch(resume_id=resume_id, jd_id=jd_id, **fields)
        self.db.add(row)
        self.db.flush()
        return row

    def map_for_resume(self, resume_id: int, jd_ids: list[int]) -> dict[int, JDMatch]:
        """Return {jd_id: JDMatch} for a resume across the given JD ids."""
        if not jd_ids:
            return {}
        rows = (
            self.db.query(JDMatch)
            .filter(JDMatch.resume_id == resume_id, JDMatch.jd_id.in_(jd_ids))
            .all()
        )
        return {row.jd_id: row for row in rows}

    def commit(self) -> None:
        self.db.commit()
