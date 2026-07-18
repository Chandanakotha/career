"""Template Service (Stage 12).

Manages the single email template per user and renders it for a contact,
replacing the supported placeholders. Unknown/missing values become blank —
never guessed.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.models.email_contact import EmailContact
from app.models.email_template import EmailTemplate
from app.repositories.email_template_repository import EmailTemplateRepository
from app.services.resume_service import ResumeServiceError

SUPPORTED_VARIABLES = ["name", "company", "job_title"]
_PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class EmailTemplateService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = EmailTemplateRepository(db)

    def get(self, user_id: int) -> EmailTemplate | None:
        return self.repo.get(user_id)

    def get_or_empty(self, user_id: int) -> dict:
        template = self.repo.get(user_id)
        if template is None:
            return {"subject": "", "body": "", "signature": "", "exists": False, "updated_at": None}
        return {
            "subject": template.subject,
            "body": template.body,
            "signature": template.signature or "",
            "exists": True,
            "updated_at": template.updated_at.isoformat() if template.updated_at else None,
        }

    def save(self, user_id: int, subject: str, body: str, signature: str | None) -> dict:
        subject = (subject or "").strip()
        body = (body or "").strip()
        if not subject:
            raise ResumeServiceError(422, "Email subject is required.")
        if not body:
            raise ResumeServiceError(422, "Email body is required.")
        template = self.repo.upsert(user_id, subject[:255], body, (signature or "").strip() or None)
        self.repo.commit()
        self.repo.refresh(template)
        return self.get_or_empty(user_id)

    def save_signature(self, user_id: int, signature: str | None) -> dict:
        """Update only the signature, leaving subject/body untouched.

        Settings (Stage 15) exposes the signature on its own, so it can't go
        through :meth:`save` — that requires a subject and body, which a user who
        hasn't written their template yet doesn't have.
        """
        existing = self.repo.get(user_id)
        template = self.repo.upsert(
            user_id,
            existing.subject if existing else "",
            existing.body if existing else "",
            (signature or "").strip() or None,
        )
        self.repo.commit()
        self.repo.refresh(template)
        return self.get_or_empty(user_id)

    def require_valid(self, user_id: int) -> EmailTemplate:
        """Return the template, raising a clear error if it's missing/incomplete."""
        template = self.repo.get(user_id)
        if template is None:
            raise ResumeServiceError(422, "No email template found. Create one before sending.")
        if not (template.subject or "").strip():
            raise ResumeServiceError(422, "The email template has no subject.")
        if not (template.body or "").strip():
            raise ResumeServiceError(422, "The email template has no body.")
        return template

    # ------------------------------------------------------------------
    def render(self, template: EmailTemplate, contact: EmailContact) -> tuple[str, str]:
        """Return (subject, html_body) for a contact with placeholders replaced."""
        values = {
            "name": contact.name or "",
            "company": contact.company or "",
            "job_title": contact.job_title or "",
        }
        subject = self._substitute(template.subject or "", values)
        body = self._substitute(template.body or "", values)
        signature = self._substitute(template.signature or "", values)

        full = body
        if signature:
            full = f"{body}\n\n{signature}"
        return subject, self._to_html(full)

    def _substitute(self, text: str, values: dict) -> str:
        # Replace supported placeholders; unknown ones become blank.
        return _PLACEHOLDER_RE.sub(lambda m: values.get(m.group(1).lower(), ""), text)

    def _to_html(self, text: str) -> str:
        # Preserve line breaks in a minimal HTML wrapper.
        escaped = (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        return "<div style=\"font-family: sans-serif; white-space: pre-wrap;\">" + escaped + "</div>"

    def preview(self, user_id: int, sample: dict | None = None) -> dict:
        """Render a preview using a sample contact (for the live preview UI)."""
        template = self.repo.get(user_id)
        if template is None:
            return {"subject": "", "body": ""}
        sample = sample or {"name": "Alex Doe", "company": "Acme Corp", "job_title": "Recruiter"}

        class _Sample:
            name = sample.get("name", "")
            company = sample.get("company", "")
            job_title = sample.get("job_title", "")
        subject, html = self.render(template, _Sample())
        return {"subject": subject, "body": html}
