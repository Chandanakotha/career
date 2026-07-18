"""Data-access for the (single) email template per user."""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.email_template import EmailTemplate


class EmailTemplateRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> Optional[EmailTemplate]:
        return self.db.query(EmailTemplate).filter(EmailTemplate.user_id == user_id).first()

    def upsert(self, user_id: int, subject: str, body: str, signature: str | None) -> EmailTemplate:
        template = self.get(user_id)
        if template is None:
            template = EmailTemplate(user_id=user_id, subject=subject, body=body, signature=signature)
            self.db.add(template)
        else:
            template.subject = subject
            template.body = body
            template.signature = signature
        self.db.flush()
        return template

    def commit(self) -> None:
        self.db.commit()

    def refresh(self, template: EmailTemplate) -> None:
        self.db.refresh(template)
