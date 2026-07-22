"""Google OAuth + Gmail connection service.

Owns the OAuth authorization-code flow and token lifecycle for connecting a
user's Gmail account so cold emails can be sent from it. All Google HTTP calls
use httpx (already a dependency); there is no google-api-python-client
requirement. Tokens are stored encrypted via ``app.utils.crypto``.

Flow:
  authorization_url()  -> user consents at Google
  handle_callback()    -> exchange code, fetch address, store encrypted tokens
  get_valid_access_token() -> return a live token, refreshing if expired
  disconnect()         -> revoke at Google + delete the row
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

import httpx
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.gmail_account import GmailAccount
from app.repositories.gmail_account_repository import GmailAccountRepository
from app.services.resume_service import ResumeServiceError
from app.utils.crypto import decrypt_token, encrypt_token

logger = get_logger(__name__)

# Gmail send + identity. gmail.send is the minimal scope that can send but not
# read mail; openid/email let us learn which address was connected.
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "openid",
    "email",
]

_AUTH_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
_USERINFO_ENDPOINT = "https://openidconnect.googleapis.com/v1/userinfo"
_REVOKE_ENDPOINT = "https://oauth2.googleapis.com/revoke"

_STATE_PURPOSE = "gmail_oauth_state"
_HTTP_TIMEOUT = 15.0


class GmailOAuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GmailAccountRepository(db)

    # ------------------------------------------------------------------
    # State token (carries the user identity through the browser redirect)
    # ------------------------------------------------------------------
    def _encode_state(self, user_id: int) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "purpose": _STATE_PURPOSE,
            "iat": now,
            "exp": now + timedelta(minutes=15),
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    def _decode_state(self, state: str) -> Optional[int]:
        try:
            payload = jwt.decode(state, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        except Exception:
            return None
        if payload.get("purpose") != _STATE_PURPOSE:
            return None
        try:
            return int(payload.get("sub"))
        except (TypeError, ValueError):
            return None

    # ------------------------------------------------------------------
    # Authorization
    # ------------------------------------------------------------------
    def authorization_url(self, user_id: int) -> str:
        if not settings.google_oauth_configured:
            raise ResumeServiceError(
                503, "Gmail sending is not configured on the server (missing Google OAuth client)."
            )
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(GMAIL_SCOPES),
            # offline + consent so Google returns a refresh token we can store.
            "access_type": "offline",
            "prompt": "consent",
            "include_granted_scopes": "true",
            "state": self._encode_state(user_id),
        }
        return f"{_AUTH_ENDPOINT}?{urlencode(params)}"

    # ------------------------------------------------------------------
    # Callback / token exchange
    # ------------------------------------------------------------------
    def handle_callback(self, code: str, state: str) -> GmailAccount:
        user_id = self._decode_state(state)
        if user_id is None:
            raise ResumeServiceError(400, "Invalid or expired OAuth state. Please try connecting again.")

        token_data = self._exchange_code(code)
        access_token = token_data.get("access_token")
        if not access_token:
            raise ResumeServiceError(502, "Google did not return an access token.")
        refresh_token = token_data.get("refresh_token")  # may be absent on re-consent
        expiry = self._expiry_from(token_data.get("expires_in"))
        email_address = self._fetch_email(access_token)

        account = self.repo.upsert(
            user_id,
            email_address=email_address,
            access_token_enc=encrypt_token(access_token),
            refresh_token_enc=encrypt_token(refresh_token) if refresh_token else None,
            token_expiry=expiry,
            scopes=" ".join(GMAIL_SCOPES),
        )
        logger.info("gmail connected", extra={"user_id": user_id})
        return account

    def _exchange_code(self, code: str) -> dict:
        data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
            "grant_type": "authorization_code",
        }
        try:
            resp = httpx.post(_TOKEN_ENDPOINT, data=data, timeout=_HTTP_TIMEOUT)
        except httpx.HTTPError as exc:
            raise ResumeServiceError(502, f"Could not reach Google to exchange the code: {exc}")
        if resp.status_code != 200:
            logger.warning("gmail token exchange failed", extra={"status": resp.status_code})
            raise ResumeServiceError(400, "Google rejected the authorization code. Please try again.")
        return resp.json()

    def _fetch_email(self, access_token: str) -> str:
        try:
            resp = httpx.get(
                _USERINFO_ENDPOINT,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=_HTTP_TIMEOUT,
            )
        except httpx.HTTPError as exc:
            raise ResumeServiceError(502, f"Could not read the connected Google account: {exc}")
        if resp.status_code != 200:
            raise ResumeServiceError(502, "Could not read the connected Google account.")
        email = (resp.json() or {}).get("email")
        if not email:
            raise ResumeServiceError(502, "The connected Google account did not expose an email address.")
        return email

    @staticmethod
    def _expiry_from(expires_in) -> Optional[datetime]:
        try:
            seconds = int(expires_in)
        except (TypeError, ValueError):
            return None
        return datetime.now(timezone.utc) + timedelta(seconds=seconds)

    # ------------------------------------------------------------------
    # Access-token lifecycle
    # ------------------------------------------------------------------
    def get_valid_access_token(self, account: GmailAccount) -> str:
        """Return a usable access token, refreshing it if expired/near-expiry.

        Raises ``ResumeServiceError`` if the token is expired and cannot be
        refreshed (revoked / no refresh token) — the caller surfaces this as
        "reconnect your Gmail".
        """
        if not self._is_expired(account.token_expiry):
            try:
                return decrypt_token(account.access_token_enc)
            except ValueError:
                pass  # fall through to refresh

        if not account.refresh_token_enc:
            raise ResumeServiceError(
                400, "Your Gmail connection has expired. Please reconnect Gmail to continue sending."
            )
        try:
            refresh_token = decrypt_token(account.refresh_token_enc)
        except ValueError:
            raise ResumeServiceError(
                400, "Your Gmail connection is invalid. Please reconnect Gmail."
            )

        token_data = self._refresh(refresh_token)
        access_token = token_data.get("access_token")
        if not access_token:
            raise ResumeServiceError(
                400, "Your Gmail connection has expired. Please reconnect Gmail to continue sending."
            )
        self.repo.update_tokens(
            account,
            access_token_enc=encrypt_token(access_token),
            token_expiry=self._expiry_from(token_data.get("expires_in")),
        )
        return access_token

    def _refresh(self, refresh_token: str) -> dict:
        data = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
        try:
            resp = httpx.post(_TOKEN_ENDPOINT, data=data, timeout=_HTTP_TIMEOUT)
        except httpx.HTTPError as exc:
            raise ResumeServiceError(502, f"Could not reach Google to refresh the token: {exc}")
        if resp.status_code != 200:
            # Refresh token revoked or invalid -> force a reconnect.
            raise ResumeServiceError(
                400, "Your Gmail connection has expired. Please reconnect Gmail to continue sending."
            )
        return resp.json()

    @staticmethod
    def _is_expired(expiry: Optional[datetime]) -> bool:
        if expiry is None:
            return True
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        # 60s skew so we refresh just before, not just after, expiry.
        return expiry <= datetime.now(timezone.utc) + timedelta(seconds=60)

    # ------------------------------------------------------------------
    # Status / disconnect
    # ------------------------------------------------------------------
    def status(self, user_id: int) -> dict:
        account = self.repo.get_by_user(user_id)
        return {
            "connected": account is not None,
            "email": account.email_address if account else None,
            "connected_at": account.connected_at.isoformat() if account and account.connected_at else None,
            "configured": settings.google_oauth_configured,
        }

    def disconnect(self, user_id: int) -> dict:
        account = self.repo.get_by_user(user_id)
        if account is None:
            return {"disconnected": False, "message": "No Gmail account is connected."}
        # Best-effort revoke at Google; never fail the disconnect on a network error.
        try:
            token = decrypt_token(account.refresh_token_enc or account.access_token_enc)
            httpx.post(_REVOKE_ENDPOINT, params={"token": token}, timeout=_HTTP_TIMEOUT)
        except Exception:  # noqa: BLE001
            logger.warning("gmail token revoke failed (deleting locally anyway)", extra={"user_id": user_id})
        self.repo.delete(user_id)
        logger.info("gmail disconnected", extra={"user_id": user_id})
        return {"disconnected": True, "message": "Gmail account disconnected."}
