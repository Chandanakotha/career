"""Gmail connection API routes.

    GET    /gmail/connect      -> { authorization_url }   (auth)
    GET    /gmail/callback     -> browser redirect back to the frontend (public)
    GET    /gmail/status       -> { connected, email, ... } (auth)
    DELETE /gmail/disconnect   -> revoke + delete            (auth)

The callback is hit by the browser after Google consent (no Authorization
header), so the user is identified by the signed `state` minted in /connect.
"""

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.config import settings
from app.core.logging import get_logger
from app.middleware import rate_limit
from app.models.user import User
from app.services.gmail_oauth_service import GmailOAuthService
from app.services.resume_service import ResumeServiceError

router = APIRouter()
logger = get_logger(__name__)

# The connect/callback surface touches Google on every hit; keep it modestly
# throttled per IP.
_CONNECT_LIMIT = rate_limit(times=20, seconds=300)


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


def _frontend_redirect(status_value: str, reason: str | None = None) -> RedirectResponse:
    # Return the browser to the cold-email campaign page with a status flag the
    # frontend reads to toast success/failure.
    params = {"gmail": status_value}
    if reason:
        params["reason"] = reason
    base = settings.FRONTEND_URL.rstrip("/")
    return RedirectResponse(url=f"{base}/cold-emails/campaign?{urlencode(params)}")


@router.get("/connect", dependencies=[_CONNECT_LIMIT])
def connect(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Return the Google OAuth URL the frontend should redirect the user to."""
    try:
        url = GmailOAuthService(db).authorization_url(current_user.id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return {"authorization_url": url}


@router.get("/callback", dependencies=[_CONNECT_LIMIT])
def callback(
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None),
    db: Session = Depends(get_db),
):
    """Handle Google's redirect: exchange the code, store tokens, bounce back."""
    if error or not code or not state:
        return _frontend_redirect("error", reason=error or "missing_code")
    try:
        GmailOAuthService(db).handle_callback(code, state)
    except ResumeServiceError as exc:
        logger.warning("gmail callback failed", extra={"detail": exc.detail})
        return _frontend_redirect("error", reason="exchange_failed")
    except Exception:  # noqa: BLE001 - a callback must always redirect, never 500
        logger.exception("gmail callback unexpected error")
        return _frontend_redirect("error", reason="unexpected")
    return _frontend_redirect("connected")


@router.get("/status")
def status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Connection status for the current user."""
    return GmailOAuthService(db).status(current_user.id)


@router.delete("/disconnect")
def disconnect(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Revoke the Google tokens and delete the stored connection."""
    return GmailOAuthService(db).disconnect(current_user.id)
