"""Settings API routes (Stage 15).

Every route is authenticated and scoped to the calling user — there is no way to
address another user's settings. Three operations additionally require the
password, because a hijacked session alone must not be able to take over or
destroy an account: changing the email, changing the password, and deleting the
account.

  * ``GET    /settings``                  -> everything the page needs, one call
  * ``PUT    /settings/profile``          -> name, job title, links
  * ``POST   /settings/profile/photo``    -> upload a profile photo
  * ``GET    /settings/profile/photo``    -> serve it back
  * ``DELETE /settings/profile/photo``    -> remove it
  * ``PUT    /settings/account``          -> request an email change (sends OTP)
  * ``POST   /settings/account/verify``   -> confirm the OTP; returns a new token
  * ``DELETE /settings/account/pending``  -> abandon a pending email change
  * ``PUT    /settings/password``         -> change password; returns a new token
  * ``POST   /settings/logout-all``       -> revoke every session
  * ``PUT    /settings/preferences``      -> resume / application / campaign
  * ``PUT    /settings/notifications``    -> notification toggles
  * ``POST   /settings/export``           -> download all account data (JSON)
  * ``DELETE /settings/data/{resource}``  -> clear ATS reports / JDs / contacts
  * ``DELETE /settings/account``          -> delete the account permanently
"""

from __future__ import annotations

from urllib.parse import quote

from typing import Optional

import jwt
from fastapi import APIRouter, Depends, File, HTTPException, Path, UploadFile, status
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.config import settings as app_config
from app.models.user import User
from app.schemas.auth import TokenResponse
from app.schemas.settings import (
    AccountDeleteRequest,
    EmailChangeRequest,
    EmailChangeVerify,
    MessageResponse,
    NotificationsResponse,
    NotificationsUpdate,
    PasswordUpdate,
    PreferencesResponse,
    PreferencesUpdate,
    ProfileResponse,
    ProfileUpdate,
    SettingsResponse,
)
from app.services.resume_service import ResumeServiceError
from app.services.settings.settings_service import SettingsService
from app.utils.security import create_access_token

router = APIRouter()

# Profile photos are small; cap the read well below the resume limit.
_MAX_PHOTO_READ = 2 * 1024 * 1024 + 1


def get_settings_service(db: Session = Depends(get_db)) -> SettingsService:
    return SettingsService(db)


# Read-only view of the caller's token, used purely to *describe* the current
# session. auto_error=False on purpose: authentication is get_current_user's job
# on the same route, and this dependency must not be a second gate that rejects
# first with a less useful error.
_session_token = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_token_payload(token: Optional[str] = Depends(_session_token)) -> dict:
    """Decoded claims of the calling token, so Security can describe *this* session."""
    if not token:
        return {}
    try:
        return jwt.decode(token, app_config.SECRET_KEY, algorithms=[app_config.ALGORITHM])
    except InvalidTokenError:
        return {}


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


async def _read_photo(file: UploadFile) -> bytes:
    """Read an uploaded image, one byte past the cap so 'too large' is detectable."""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(256 * 1024)
        if not chunk:
            break
        total += len(chunk)
        chunks.append(chunk)
        if total > _MAX_PHOTO_READ:
            break
    return b"".join(chunks)


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------
@router.get("", response_model=SettingsResponse)
def get_settings(
    payload: dict = Depends(get_token_payload),
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Full settings payload: profile, account, security, preferences, notifications, about."""
    return service.overview(current_user, payload)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
@router.put("/profile", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    try:
        # exclude_unset: only the fields the client actually sent are touched.
        profile = service.profile.update(current_user, **payload.model_dump(exclude_unset=True))
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {"profile": profile}


@router.post("/profile/photo", response_model=ProfileResponse)
async def upload_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    data = await _read_photo(file)
    try:
        profile = service.profile.upload_photo(
            current_user, file.filename or "", file.content_type, data
        )
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {"profile": profile}


@router.get("/profile/photo")
def get_photo(
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    try:
        data, media_type = service.profile.read_photo(current_user)
    except ResumeServiceError as exc:
        raise _handle(exc)
    filename = quote(f"profile.{media_type.split('/')[-1]}")
    return Response(
        content=data,
        media_type=media_type,
        headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{filename}",
            # Private: a profile photo is the user's own, never a shared cache's.
            "Cache-Control": "private, max-age=300",
        },
    )


@router.delete("/profile/photo", response_model=ProfileResponse)
def delete_photo(
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    return {"profile": service.profile.delete_photo(current_user)}


# ---------------------------------------------------------------------------
# Account (email change)
# ---------------------------------------------------------------------------
@router.put("/account", response_model=MessageResponse)
def request_email_change(
    payload: EmailChangeRequest,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Start an email change: verifies the password, sends an OTP to the new address."""
    try:
        result = service.profile.request_email_change(
            current_user, payload.new_email, payload.password
        )
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {"message": result["message"]}


@router.post("/account/verify", response_model=TokenResponse)
def verify_email_change(
    payload: EmailChangeVerify,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Confirm the OTP and switch the address.

    A new token is issued because the JWT subject *is* the email address: the
    caller's existing token stops resolving the moment the address changes.
    """
    try:
        user = service.profile.verify_email_change(current_user, payload.code)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {
        "access_token": create_access_token(subject=user.email),
        "token_type": "bearer",
        "user": user,
    }


@router.delete("/account/pending", response_model=ProfileResponse)
def cancel_email_change(
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    return {"profile": service.profile.cancel_email_change(current_user)}


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------
@router.put("/password", response_model=TokenResponse)
def change_password(
    payload: PasswordUpdate,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Change the password, then sign every *other* device out.

    A password change is how a user reacts to a suspected compromise, so it
    revokes all outstanding sessions. The caller gets a fresh token so the device
    they're actually using stays signed in.
    """
    try:
        service.security.change_password(
            current_user, payload.current_password, payload.new_password
        )
    except ResumeServiceError as exc:
        raise _handle(exc)

    service.security.logout_all(current_user)
    return {
        "access_token": create_access_token(subject=current_user.email),
        "token_type": "bearer",
        "user": current_user,
    }


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Revoke every session, including this one."""
    return {"message": service.security.logout_all(current_user)["message"]}


# ---------------------------------------------------------------------------
# Preferences & notifications
# ---------------------------------------------------------------------------
@router.put("/preferences", response_model=PreferencesResponse)
def update_preferences(
    payload: PreferencesUpdate,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    try:
        prefs = service.preferences.update(
            current_user.id, **payload.model_dump(exclude_unset=True)
        )
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {"preferences": prefs}


@router.put("/notifications", response_model=NotificationsResponse)
def update_notifications(
    payload: NotificationsUpdate,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    return {"notifications": service.notifications.update(current_user.id, payload.preferences)}


# ---------------------------------------------------------------------------
# Data management
# ---------------------------------------------------------------------------
@router.post("/export")
def export_data(
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Download every record held for this account as a JSON bundle."""
    try:
        content, media_type, ext = service.exporter.to_json(current_user)
    except Exception:  # noqa: BLE001 - an export must fail cleanly, not 500 raw
        raise HTTPException(status_code=500, detail="Export failed. Please try again.")
    filename = quote(f"career-account-data.{ext}")
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@router.delete("/data/{resource}")
def delete_resource(
    resource: str = Path(..., description="ats-reports | job-descriptions | contacts"),
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    try:
        return service.deletion.delete_resource(current_user.id, resource)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.delete("/account", status_code=status.HTTP_200_OK)
def delete_account(
    payload: AccountDeleteRequest,
    current_user: User = Depends(get_current_user),
    service: SettingsService = Depends(get_settings_service),
):
    """Permanently delete the account, its files and every related record."""
    try:
        return service.deletion.delete_account(current_user, payload.password)
    except ResumeServiceError as exc:
        raise _handle(exc)
