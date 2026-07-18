"""Contact Service (Stage 11) — orchestration.

Single-contact CRUD, server-side list (search + filter + sort + pagination),
bulk actions and export. Delegates validation, duplicate detection and export to
their dedicated services. Ownership is enforced on every operation.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import Session

from app.models.email_contact import EmailContact
from app.repositories.contact_repository import ContactRepository
from app.services.contact_export_service import ContactExportService
from app.services.contact_validation_service import (
    ContactValidationError,
    ContactValidationService,
)
from app.services.duplicate_detection_service import DuplicateDetectionService
from app.services.resume_service import ResumeServiceError
from app.utils.contact_status import is_valid_status


class ContactService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ContactRepository(db)
        self.validator = ContactValidationService()
        self.duplicates = DuplicateDetectionService(self.repo)
        self.exporter = ContactExportService()

    # ------------------------------------------------------------------
    def _validate(self, fields: dict) -> dict:
        try:
            return self.validator.validate_contact(fields)
        except ContactValidationError as exc:
            raise ResumeServiceError(422, exc.detail)

    def create_single(self, user_id: int, fields: dict) -> dict:
        cleaned = self._validate(fields)
        if self.duplicates.find(user_id, cleaned["email"]) is not None:
            raise ResumeServiceError(409, f"A contact with email '{cleaned['email']}' already exists.")
        contact = self.repo.create(user_id=user_id, **cleaned)
        self.repo.commit()
        self.repo.refresh(contact)
        return self.serialize(contact)

    def get_or_404(self, user_id: int, contact_id: int) -> EmailContact:
        contact = self.repo.get_by_id(user_id, contact_id)
        if contact is None:
            raise ResumeServiceError(404, "Contact not found.")
        return contact

    def get(self, user_id: int, contact_id: int) -> dict:
        return self.serialize(self.get_or_404(user_id, contact_id))

    def update(self, user_id: int, contact_id: int, fields: dict) -> dict:
        contact = self.get_or_404(user_id, contact_id)
        merged = {
            "name": fields.get("name", contact.name),
            "email": fields.get("email", contact.email),
            "company": fields.get("company", contact.company),
            "job_title": fields.get("job_title", contact.job_title),
            "phone": fields.get("phone", contact.phone),
            "linkedin": fields.get("linkedin", contact.linkedin),
            "notes": fields.get("notes", contact.notes),
            "status": fields.get("status", contact.status),
        }
        cleaned = self._validate(merged)
        # If the email changed, ensure it doesn't collide with another contact.
        if cleaned["email"] != contact.email.lower():
            other = self.duplicates.find(user_id, cleaned["email"])
            if other is not None and other.id != contact.id:
                raise ResumeServiceError(409, f"Another contact already uses '{cleaned['email']}'.")
        for key, value in cleaned.items():
            setattr(contact, key, value)
        self.repo.commit()
        self.repo.refresh(contact)
        return self.serialize(contact)

    def delete(self, user_id: int, contact_id: int) -> None:
        contact = self.get_or_404(user_id, contact_id)
        self.repo.delete(contact)
        self.repo.commit()

    # ------------------------------------------------------------------
    # Bulk actions
    # ------------------------------------------------------------------
    def bulk_delete(self, user_id: int, ids: list[int]) -> int:
        count = self.repo.bulk_delete(user_id, ids)
        self.repo.commit()
        return count

    def bulk_update_status(self, user_id: int, ids: list[int], status: str) -> int:
        if not is_valid_status(status):
            raise ResumeServiceError(422, f"Invalid status '{status}'.")
        count = self.repo.bulk_update_status(user_id, ids, status)
        self.repo.commit()
        return count

    # ------------------------------------------------------------------
    # List + export
    # ------------------------------------------------------------------
    def _conditions(self, search, status, company, job_title, date_from, date_to) -> list:
        conds: list = []
        term = (search or "").strip().lower()
        if term:
            like = f"%{term}%"
            conds.append(or_(
                func.lower(EmailContact.name).like(like),
                func.lower(EmailContact.email).like(like),
                func.lower(EmailContact.company).like(like),
                func.lower(EmailContact.job_title).like(like),
                func.lower(cast(EmailContact.created_at, String)).like(like),
            ))
        if status and status.lower() != "all":
            conds.append(EmailContact.status == status)
        if company and company.strip():
            conds.append(func.lower(EmailContact.company).like(f"%{company.strip().lower()}%"))
        if job_title and job_title.strip():
            conds.append(func.lower(EmailContact.job_title).like(f"%{job_title.strip().lower()}%"))
        if date_from is not None:
            conds.append(EmailContact.created_at >= date_from)
        if date_to is not None:
            conds.append(EmailContact.created_at < (date_to + timedelta(days=1)))
        return conds

    def list(
        self,
        user_id: int,
        search: Optional[str] = None,
        status: Optional[str] = None,
        company: Optional[str] = None,
        job_title: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        sort: str = "newest",
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        conditions = self._conditions(search, status, company, job_title, date_from, date_to)
        rows, total = self.repo.paginate(user_id, conditions, sort, page, page_size)
        return {
            "total": total,
            "page": max(1, page),
            "page_size": page_size,
            "summary": self.repo.summary(user_id),
            "contacts": [self.serialize(c) for c in rows],
        }

    def export(self, user_id: int, fmt: str = "csv", ids: Optional[list[int]] = None,
               search=None, status=None, company=None, job_title=None,
               date_from=None, date_to=None) -> tuple[bytes, str, str]:
        if ids:
            contacts = self.repo.list_by_ids(user_id, ids)
        else:
            conditions = self._conditions(search, status, company, job_title, date_from, date_to)
            contacts = self.repo.all_for_user(user_id, conditions)
        return self.exporter.export(contacts, fmt)

    # ------------------------------------------------------------------
    def serialize(self, c: EmailContact) -> dict:
        return {
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "company": c.company,
            "job_title": c.job_title,
            "phone": c.phone,
            "linkedin": c.linkedin,
            "notes": c.notes,
            "status": c.status,
            "imported_date": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
