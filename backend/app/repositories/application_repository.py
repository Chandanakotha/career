"""Data-access layer for job applications (Stage 9 + Stage 10).

Every query is scoped by ``user_id``. Listing is done server-side (filter + search
+ sort + pagination) so the tracker scales to thousands of records.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.application import Application
from app.utils.application_status import STATUS_GROUPS, RESPONSE_STATUSES

# Sort key -> order_by builder. Score sorts keep unmatched rows last.
_SORTS = {
    "newest": lambda: (Application.applied_date.desc(), Application.id.desc()),
    "oldest": lambda: (Application.applied_date.asc(), Application.id.asc()),
    "company_az": lambda: (func.lower(Application.company_name).asc(), Application.id.desc()),
    "company_za": lambda: (func.lower(Application.company_name).desc(), Application.id.desc()),
    "title_az": lambda: (func.lower(Application.job_title).asc(), Application.id.desc()),
    "score_desc": lambda: (Application.match_score.is_(None), Application.match_score.desc(), Application.id.desc()),
    "score_asc": lambda: (Application.match_score.is_(None), Application.match_score.asc(), Application.id.desc()),
}


class ApplicationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------- Stage 9 apply/unapply ----------
    def get_by_jd(self, user_id: int, jd_id: int) -> Optional[Application]:
        return (
            self.db.query(Application)
            .filter(Application.user_id == user_id, Application.jd_id == jd_id)
            .first()
        )

    def create(self, **fields) -> Application:
        app = Application(**fields)
        self.db.add(app)
        self.db.flush()
        return app

    def delete(self, app: Application) -> None:
        self.db.delete(app)

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, app: Application) -> None:
        self.db.refresh(app)

    # ---------- Stage 10 tracker ----------
    def get_by_id(self, user_id: int, app_id: int) -> Optional[Application]:
        return (
            self.db.query(Application)
            .filter(Application.id == app_id, Application.user_id == user_id)
            .first()
        )

    def paginate(self, user_id: int, conditions: list, sort: str,
                 page: int, page_size: int) -> tuple[list[Application], int]:
        query = self.db.query(Application).filter(Application.user_id == user_id)
        for cond in conditions:
            query = query.filter(cond)

        total = query.order_by(None).count()

        order = _SORTS.get(sort, _SORTS["newest"])()
        query = query.order_by(*order)

        page = max(1, page)
        page_size = max(1, min(200, page_size))
        rows = query.offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def summary(self, user_id: int) -> dict:
        """Aggregate counts per status (one query) rolled up into groups."""
        rows = (
            self.db.query(Application.status, func.count(Application.id))
            .filter(Application.user_id == user_id)
            .group_by(Application.status)
            .all()
        )
        by_status = {status: count for status, count in rows}
        total = sum(by_status.values())

        def group_count(group: str) -> int:
            return sum(by_status.get(s, 0) for s in STATUS_GROUPS.get(group, []))

        responded = sum(by_status.get(s, 0) for s in RESPONSE_STATUSES)
        return {
            "total": total,
            "waiting": group_count("Waiting"),
            "interviews": group_count("Interview"),
            "offers": group_count("Offer"),
            "selected": group_count("Selected"),
            "rejected": group_count("Rejected"),
            "response_rate": round(100 * responded / total) if total else 0,
        }
