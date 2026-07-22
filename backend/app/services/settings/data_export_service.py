"""Data Export Service (Stage 15).

Builds a complete, portable copy of everything the app holds for one user — the
"download my data" bundle. Read-only and scoped by ``user_id``.

JSON is the only format offered, deliberately: this is a faithful dump of related
records (resumes, reports, matches, applications, contacts, campaigns), and
flattening that into a spreadsheet would lose the structure. Per-module tabular
exports already exist where they make sense — contacts (Stage 11) and analytics
(Stage 14).

Resume *files* are described but not embedded; the bundle stays a readable
document rather than a base64 blob, and the files remain downloadable from the
resume module while the account exists.
"""

from __future__ import annotations

import json
from datetime import date, datetime

from sqlalchemy.orm import Session

from app.models.application import Application
from app.models.ats_report import ATSReport
from app.models.ats_score_report import ATSScoreReport
from app.models.email_campaign import Campaign, EmailCampaignConfig, EmailLog
from app.models.email_contact import EmailContact
from app.models.email_template import EmailTemplate
from app.models.jd_match import JDMatch
from app.models.job_description import JobDescription
from app.models.resume import Resume
from app.models.setting import Setting
from app.models.user import User


def _value(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _row(obj, exclude: tuple = ()) -> dict:
    """Serialise a model row from its own columns (no hand-maintained field lists)."""
    return {
        column.name: _value(getattr(obj, column.name))
        for column in obj.__table__.columns
        if column.name not in exclude
    }


class DataExportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build(self, user: User) -> dict:
        """The full bundle as a plain dict."""
        uid = user.id

        def rows(model, exclude: tuple = ()):
            return [
                _row(r, exclude)
                for r in self.db.query(model).filter(model.user_id == uid).all()
            ]

        # JDMatch carries no user_id — it is owned via its resume, so it has to
        # be scoped through the join rather than a direct filter.
        matches = [
            _row(m)
            for m in (
                self.db.query(JDMatch)
                .join(Resume, JDMatch.resume_id == Resume.id)
                .filter(Resume.user_id == uid)
                .all()
            )
        ]

        return {
            "export_version": 1,
            "generated_at": datetime.utcnow().isoformat(),
            # Secrets never leave the database, not even in the owner's own export:
            # the password hash and the recovery-code hash are credentials, not
            # user data.
            "account": _row(user, exclude=("hashed_password", "recovery_code_hash")),
            "settings": rows(Setting),
            "resumes": rows(Resume),
            "ats_reports": rows(ATSReport),
            "ats_score_reports": rows(ATSScoreReport),
            "job_descriptions": rows(JobDescription),
            "jd_matches": matches,
            "applications": rows(Application),
            "email_contacts": rows(EmailContact),
            "email_templates": rows(EmailTemplate),
            "email_campaign_config": rows(EmailCampaignConfig),
            "campaigns": rows(Campaign),
            "email_logs": rows(EmailLog),
        }

    def to_json(self, user: User) -> tuple[bytes, str, str]:
        """Return (bytes, media_type, extension) for the download."""
        payload = self.build(user)
        data = json.dumps(payload, indent=2, default=str).encode("utf-8")
        return data, "application/json", "json"

    def summary(self, user: User) -> dict:
        """Row counts per section — shown before the user commits to a download."""
        bundle = self.build(user)
        return {
            key: len(value)
            for key, value in bundle.items()
            if isinstance(value, list)
        }
