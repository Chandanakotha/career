"""Duplicate Detection Service (Stage 11).

A duplicate is a contact with the **same email address** (case-insensitive) for
the same user. This service centralises that rule so import, single-create and
update all agree on what "duplicate" means.
"""

from __future__ import annotations

from app.models.email_contact import EmailContact
from app.repositories.contact_repository import ContactRepository


class DuplicateDetectionService:
    def __init__(self, repo: ContactRepository) -> None:
        self.repo = repo

    @staticmethod
    def key(email: str) -> str:
        return (email or "").strip().lower()

    def existing_map(self, user_id: int) -> dict[str, EmailContact]:
        """Snapshot of the user's contacts keyed by email (for bulk import)."""
        return self.repo.email_map(user_id)

    def find(self, user_id: int, email: str) -> EmailContact | None:
        return self.repo.get_by_email(user_id, email)
