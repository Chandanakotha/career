"""Status Update Service (Stage 10).

Validates and applies application status changes. Any status may be set at any
time (no forced workflow), but the value must be one of the allowed statuses.
"""

from __future__ import annotations

from app.models.application import Application
from app.services.resume_service import ResumeServiceError
from app.utils.application_status import STATUSES, is_valid_status


class StatusUpdateService:
    def validate(self, status: str) -> str:
        clean = (status or "").strip()
        if not is_valid_status(clean):
            raise ResumeServiceError(
                422,
                f"Invalid status '{status}'. Allowed statuses: {', '.join(STATUSES)}.",
            )
        return clean

    def apply(self, application: Application, status: str) -> Application:
        application.status = self.validate(status)
        return application
