"""Account Deletion Service (Stage 15).

Destructive operations, kept in one place so the rules around them are visible
together: the targeted "delete all X" clears, and the irreversible account
deletion.

Two things every method here is careful about:

  * **Stored files.** ``ON DELETE CASCADE`` removes database rows, but nothing in
    the database knows about the resume and avatar blobs in storage. They are
    deleted explicitly first, or they would be orphaned forever.
  * **Proof of intent.** Deleting the account requires the current password —
    a stolen session alone must not be able to destroy someone's account.
"""

from __future__ import annotations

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
from app.services.resume_service import ResumeServiceError
from app.services.storage import StorageBackend, StorageError, get_storage
from app.utils.security import verify_password

# What DELETE /settings/data/{resource} accepts.
DELETABLE = ("ats-reports", "job-descriptions", "contacts")


class AccountDeletionService:
    def __init__(self, db: Session, storage: StorageBackend | None = None) -> None:
        self.db = db
        self.storage = storage or get_storage()

    # ==================================================================
    # Targeted clears
    # ==================================================================
    def delete_resource(self, user_id: int, resource: str) -> dict:
        if resource not in DELETABLE:
            raise ResumeServiceError(
                400, f"Unknown resource '{resource}'. Use one of: {', '.join(DELETABLE)}."
            )
        if resource == "ats-reports":
            return self._delete_ats_reports(user_id)
        if resource == "job-descriptions":
            return self._delete_job_descriptions(user_id)
        return self._delete_contacts(user_id)

    def _delete_ats_reports(self, user_id: int) -> dict:
        history = self.db.query(ATSScoreReport).filter(ATSScoreReport.user_id == user_id).delete()
        cached = self.db.query(ATSReport).filter(ATSReport.user_id == user_id).delete()
        self.db.commit()
        return {
            "resource": "ats-reports",
            "deleted": history + cached,
            "message": f"Deleted {history} ATS report(s) and {cached} cached analysis result(s).",
        }

    def _delete_job_descriptions(self, user_id: int) -> dict:
        # Matches hang off the JD (cascade), but applications reference a JD with
        # ON DELETE SET NULL, so the applications themselves survive — deleting a
        # JD must not silently delete the user's application history with it.
        count = self.db.query(JobDescription).filter(JobDescription.user_id == user_id).delete()
        self.db.commit()
        return {
            "resource": "job-descriptions",
            "deleted": count,
            "message": f"Deleted {count} job description(s). Your applications were kept.",
        }

    def _delete_contacts(self, user_id: int) -> dict:
        count = self.db.query(EmailContact).filter(EmailContact.user_id == user_id).delete()
        self.db.commit()
        return {
            "resource": "contacts",
            "deleted": count,
            "message": f"Deleted {count} contact(s). Campaign history was kept.",
        }

    # ==================================================================
    # Account deletion
    # ==================================================================
    def preview(self, user_id: int) -> dict:
        """What deleting the account would destroy (shown in the confirm dialog)."""
        def count(model, column=None):
            col = column if column is not None else model.user_id
            return self.db.query(model).filter(col == user_id).count()

        return {
            "resumes": count(Resume),
            "ats_reports": count(ATSScoreReport),
            "job_descriptions": count(JobDescription),
            "applications": count(Application),
            "contacts": count(EmailContact),
            "campaigns": count(Campaign),
        }

    def delete_account(self, user: User, password: str) -> dict:
        """Permanently delete the user, their files and every related row."""
        if not verify_password(password or "", user.hashed_password):
            raise ResumeServiceError(401, "Your password is incorrect.")

        user_id = user.id
        summary = self.preview(user_id)

        # 1. Stored blobs first — the database rows are about to disappear, and
        #    with them any record of which files belonged to this user.
        self._delete_files(user)

        # 2. Rows. The FKs cascade from `users`, but not every database enforces
        #    them (SQLite needs a pragma), so the children go explicitly. Order
        #    matters: dependents before the rows they point at.
        self.db.query(JDMatch).filter(
            JDMatch.resume_id.in_(
                self.db.query(Resume.id).filter(Resume.user_id == user_id)
            )
        ).delete(synchronize_session=False)
        for model in (
            EmailLog, Campaign, EmailCampaignConfig, EmailTemplate, EmailContact,
            Application, ATSScoreReport, ATSReport, JobDescription, Resume, Setting,
        ):
            self.db.query(model).filter(model.user_id == user_id).delete(synchronize_session=False)

        self.db.delete(user)
        self.db.commit()
        return {"deleted": True, "message": "Your account and all data have been deleted.", "removed": summary}

    def _delete_files(self, user: User) -> None:
        # Resume.file_path holds the storage key (same field ResumeService.delete uses).
        keys = [
            r.file_path
            for r in self.db.query(Resume).filter(Resume.user_id == user.id).all()
            if r.file_path
        ]
        if user.avatar_key:
            keys.append(user.avatar_key)
        for key in keys:
            try:
                self.storage.delete(key)
            except StorageError:
                # A missing or unreadable file must not block the deletion —
                # the user asked for their account to be gone.
                pass
