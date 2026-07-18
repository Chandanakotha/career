"""Queue Service (Stage 12).

Builds the ordered, capped list of contacts eligible for a send run — efficiently,
in the database. Contacts are processed oldest-first (FIFO), so already-mailed
contacts naturally fall to the bottom of subsequent runs.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.email_contact import EmailContact


class EmailQueueService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def eligible(self, user_id: int, statuses: list[str], limit: int) -> list[EmailContact]:
        """Return up to ``limit`` contacts in the given statuses, oldest first."""
        if limit <= 0:
            return []
        return (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.status.in_(statuses))
            .order_by(EmailContact.created_at.asc(), EmailContact.id.asc())
            .limit(limit)
            .all()
        )

    def count(self, user_id: int, statuses: list[str]) -> int:
        return (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.status.in_(statuses))
            .count()
        )

    def by_ids(self, user_id: int, ids: list[int], statuses: list[str] | None = None) -> list[EmailContact]:
        if not ids:
            return []
        query = self.db.query(EmailContact).filter(
            EmailContact.user_id == user_id, EmailContact.id.in_(ids)
        )
        if statuses:
            query = query.filter(EmailContact.status.in_(statuses))
        return query.all()
