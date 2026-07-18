"""Security Service (Stage 15).

Password changes and session control.

Sessions here are stateless JWTs, so there is no server-side list of devices to
enumerate. What this service can honestly report is the current session (when it
was issued, when it expires, when the user last logged in) plus a bulk revocation
switch: stamping ``User.sessions_valid_from`` makes ``get_current_user`` reject
every token issued before that instant.

Revoking is therefore all-or-nothing: a single other device cannot be signed out
on its own without a token store. Logging out the *current* session is a client
concern (drop the token) — the server has nothing to forget.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.resume_service import ResumeServiceError
from app.utils.security import hash_password, verify_password

MIN_PASSWORD_LENGTH = 6


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    """SQLite returns naive datetimes; they are stored as UTC."""
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class SecurityService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ==================================================================
    # Read
    # ==================================================================
    def overview(self, user: User, token_payload: Optional[dict] = None) -> dict:
        """Security summary for the settings page.

        ``token_payload`` is the decoded JWT of the request making this call, so
        "current session" describes the session actually being used.
        """
        payload = token_payload or {}
        issued_at = payload.get("iat")
        expires_at = payload.get("exp")

        def stamp(value) -> Optional[str]:
            if not value:
                return None
            return datetime.fromtimestamp(int(value), tz=timezone.utc).isoformat()

        valid_from = _aware(user.sessions_valid_from)
        last_login = _aware(user.last_login_at)
        return {
            "last_login_at": last_login.isoformat() if last_login else None,
            "current_session": {
                "issued_at": stamp(issued_at),
                "expires_at": stamp(expires_at),
                "active": True,
            },
            "sessions_valid_from": valid_from.isoformat() if valid_from else None,
            # Honest about the limits of stateless tokens: we can revoke all
            # sessions at once, but cannot list or target individual devices.
            "can_list_devices": False,
        }

    # ==================================================================
    # Password
    # ==================================================================
    def change_password(self, user: User, current_password: str, new_password: str) -> dict:
        if not verify_password(current_password or "", user.hashed_password):
            raise ResumeServiceError(401, "Your current password is incorrect.")

        new_password = new_password or ""
        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise ResumeServiceError(
                422, f"New password must be at least {MIN_PASSWORD_LENGTH} characters."
            )
        if verify_password(new_password, user.hashed_password):
            raise ResumeServiceError(400, "New password must be different from your current one.")

        user.hashed_password = hash_password(new_password)
        self.db.commit()
        self.db.refresh(user)
        return {"message": "Password updated."}

    # ==================================================================
    # Sessions
    # ==================================================================
    def logout_all(self, user: User) -> dict:
        """Revoke every token issued before now, on every device."""
        user.sessions_valid_from = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(user)
        return {
            "message": "Signed out of all devices. Please sign in again.",
            "sessions_valid_from": _aware(user.sessions_valid_from).isoformat(),
        }
