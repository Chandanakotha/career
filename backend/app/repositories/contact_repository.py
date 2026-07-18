"""Data-access layer for email contacts (Stage 11). Scoped by ``user_id``.

Listing and bulk operations run server-side so the module scales to large
imports (10k+). Bulk insert uses ``bulk_insert_mappings`` for speed.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.email_contact import EmailContact

_SORTS = {
    "newest": lambda: (EmailContact.created_at.desc(), EmailContact.id.desc()),
    "oldest": lambda: (EmailContact.created_at.asc(), EmailContact.id.asc()),
    "name_az": lambda: (func.lower(EmailContact.name).asc(), EmailContact.id.desc()),
    "company_az": lambda: (func.lower(EmailContact.company).asc(), EmailContact.id.desc()),
    "title_az": lambda: (func.lower(EmailContact.job_title).asc(), EmailContact.id.desc()),
}


class ContactRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ---------- writes ----------
    def create(self, **fields) -> EmailContact:
        contact = EmailContact(**fields)
        self.db.add(contact)
        self.db.flush()
        return contact

    def bulk_create(self, mappings: list[dict]) -> int:
        if not mappings:
            return 0
        self.db.bulk_insert_mappings(EmailContact, mappings)
        return len(mappings)

    def delete(self, contact: EmailContact) -> None:
        self.db.delete(contact)

    def bulk_delete(self, user_id: int, ids: list[int]) -> int:
        if not ids:
            return 0
        count = (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.id.in_(ids))
            .delete(synchronize_session=False)
        )
        return count

    def bulk_update_status(self, user_id: int, ids: list[int], status: str) -> int:
        if not ids:
            return 0
        count = (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.id.in_(ids))
            .update({EmailContact.status: status}, synchronize_session=False)
        )
        return count

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, contact: EmailContact) -> None:
        self.db.refresh(contact)

    # ---------- reads ----------
    def get_by_id(self, user_id: int, contact_id: int) -> Optional[EmailContact]:
        return (
            self.db.query(EmailContact)
            .filter(EmailContact.id == contact_id, EmailContact.user_id == user_id)
            .first()
        )

    def get_by_email(self, user_id: int, email: str) -> Optional[EmailContact]:
        return (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, func.lower(EmailContact.email) == email.strip().lower())
            .first()
        )

    def email_map(self, user_id: int) -> dict[str, EmailContact]:
        """Return {lowercased email: contact} for the user (duplicate detection)."""
        rows = self.db.query(EmailContact).filter(EmailContact.user_id == user_id).all()
        return {c.email.lower(): c for c in rows}

    def list_by_ids(self, user_id: int, ids: list[int]) -> list[EmailContact]:
        if not ids:
            return []
        return (
            self.db.query(EmailContact)
            .filter(EmailContact.user_id == user_id, EmailContact.id.in_(ids))
            .all()
        )

    def paginate(self, user_id: int, conditions: list, sort: str,
                 page: int, page_size: int) -> tuple[list[EmailContact], int]:
        query = self.db.query(EmailContact).filter(EmailContact.user_id == user_id)
        for cond in conditions:
            query = query.filter(cond)
        total = query.order_by(None).count()
        order = _SORTS.get(sort, _SORTS["newest"])()
        query = query.order_by(*order)
        page = max(1, page)
        page_size = max(1, min(500, page_size))
        rows = query.offset((page - 1) * page_size).limit(page_size).all()
        return rows, total

    def all_for_user(self, user_id: int, conditions: list | None = None) -> list[EmailContact]:
        """All matching contacts (used for export)."""
        query = self.db.query(EmailContact).filter(EmailContact.user_id == user_id)
        for cond in conditions or []:
            query = query.filter(cond)
        return query.order_by(EmailContact.created_at.desc()).all()

    def summary(self, user_id: int) -> dict:
        rows = (
            self.db.query(EmailContact.status, func.count(EmailContact.id))
            .filter(EmailContact.user_id == user_id)
            .group_by(EmailContact.status)
            .all()
        )
        by_status = {status: count for status, count in rows}
        return {
            "total": sum(by_status.values()),
            "not_mailed": by_status.get("Not Mailed", 0),
            "mailed": by_status.get("Mailed", 0),
            "failed": by_status.get("Failed", 0),
            "invalid_email": by_status.get("Invalid Email", 0),
        }
