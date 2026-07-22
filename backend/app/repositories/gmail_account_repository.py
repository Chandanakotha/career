"""Repository for the per-user Gmail connection (scoped by user_id)."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.gmail_account import GmailAccount


class GmailAccountRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_user(self, user_id: int) -> Optional[GmailAccount]:
        return self.db.query(GmailAccount).filter(GmailAccount.user_id == user_id).first()

    def upsert(
        self,
        user_id: int,
        *,
        email_address: str,
        access_token_enc: str,
        refresh_token_enc: Optional[str],
        token_expiry: Optional[datetime],
        scopes: Optional[str],
    ) -> GmailAccount:
        """Create or update the user's Gmail connection.

        On re-consent Google may omit the refresh token; in that case the existing
        stored refresh token is preserved rather than nulled.
        """
        account = self.get_by_user(user_id)
        if account is None:
            account = GmailAccount(
                user_id=user_id,
                email_address=email_address,
                access_token_enc=access_token_enc,
                refresh_token_enc=refresh_token_enc,
                token_expiry=token_expiry,
                scopes=scopes,
            )
            self.db.add(account)
        else:
            account.email_address = email_address
            account.access_token_enc = access_token_enc
            if refresh_token_enc:
                account.refresh_token_enc = refresh_token_enc
            account.token_expiry = token_expiry
            account.scopes = scopes
        self.db.commit()
        self.db.refresh(account)
        return account

    def update_tokens(
        self,
        account: GmailAccount,
        *,
        access_token_enc: str,
        token_expiry: Optional[datetime],
    ) -> GmailAccount:
        """Persist a refreshed access token (refresh token is unchanged)."""
        account.access_token_enc = access_token_enc
        account.token_expiry = token_expiry
        self.db.commit()
        self.db.refresh(account)
        return account

    def delete(self, user_id: int) -> bool:
        account = self.get_by_user(user_id)
        if account is None:
            return False
        self.db.delete(account)
        self.db.commit()
        return True
