"""Contact Validation Service (Stage 11).

Validates contact fields and normalises imported rows. Pure and reusable — used
by both single-contact creation and bulk import. No inference: a row with a
missing/invalid email is reported as invalid, not repaired.
"""

from __future__ import annotations

import re

from app.utils.contact_status import DEFAULT_STATUS, is_valid_status

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# Canonical field -> accepted header aliases (lower-cased) for import mapping.
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "name": ("name", "full name", "full_name", "contact name", "contact"),
    "email": ("email", "email address", "email_address", "e-mail", "mail"),
    "company": ("company", "company name", "company_name", "organization", "organisation"),
    "job_title": ("job title", "job_title", "title", "role", "position", "designation"),
    "phone": ("phone", "phone number", "phone_number", "mobile", "contact number"),
    "linkedin": ("linkedin", "linkedin profile", "linkedin_url", "linkedin url", "profile"),
    "notes": ("notes", "note", "remarks", "comments"),
    "status": ("status",),
}
_ALIAS_TO_FIELD = {alias: field for field, aliases in COLUMN_ALIASES.items() for alias in aliases}


class ContactValidationError(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class ContactValidationService:
    def is_valid_email(self, email: str) -> bool:
        return bool(email) and bool(EMAIL_RE.match(email.strip()))

    def map_header(self, header: str) -> str | None:
        """Map a raw column header to a canonical field name, or None if unknown."""
        return _ALIAS_TO_FIELD.get((header or "").strip().lower())

    def normalise(self, row: dict) -> dict:
        """Trim/normalise a mapped row's values."""
        clean = {}
        for key, value in row.items():
            if value is None:
                clean[key] = None
            else:
                clean[key] = str(value).strip() or None
        return clean

    def validate_contact(self, fields: dict) -> dict:
        """Validate a single contact for creation/update; raise on failure.

        Returns a cleaned dict with a valid status defaulted.
        """
        name = (fields.get("name") or "").strip()
        email = (fields.get("email") or "").strip()
        if not name:
            raise ContactValidationError("Contact name is required.")
        if not email:
            raise ContactValidationError("Email address is required.")
        if not self.is_valid_email(email):
            raise ContactValidationError(f"'{email}' is not a valid email address.")

        status = (fields.get("status") or "").strip() or DEFAULT_STATUS
        if not is_valid_status(status):
            status = DEFAULT_STATUS

        return {
            "name": name[:150],
            "email": email.lower()[:254],
            "company": _opt(fields.get("company"), 150),
            "job_title": _opt(fields.get("job_title"), 150),
            "phone": _opt(fields.get("phone"), 50),
            "linkedin": _opt(fields.get("linkedin"), 500),
            "notes": (fields.get("notes") or None) or None,
            "status": status,
        }

    def validate_import_row(self, row: dict) -> tuple[dict | None, str | None]:
        """Validate a mapped import row. Returns (cleaned, None) or (None, reason)."""
        name = (row.get("name") or "").strip()
        email = (row.get("email") or "").strip()
        if not name and not email:
            return None, "empty"  # empty row -> skipped, not counted as invalid
        if not name:
            return None, "Missing name"
        if not email:
            return None, "Missing email"
        if not self.is_valid_email(email):
            return None, f"Invalid email: {email}"
        try:
            return self.validate_contact(row), None
        except ContactValidationError as exc:
            return None, exc.detail


def _opt(value, limit: int) -> str | None:
    if value is None:
        return None
    v = str(value).strip()
    return v[:limit] if v else None
