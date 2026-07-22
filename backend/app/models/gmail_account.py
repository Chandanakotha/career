"""Gmail account connection (cold email sending from the user's own Gmail).

One row per user (unique user_id). Holds the OAuth tokens needed to send mail via
the Gmail API as that user. Tokens are stored encrypted at rest (see
``app.utils.crypto``); this model never holds plaintext tokens.
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.session import Base


class GmailAccount(Base):
    __tablename__ = "gmail_accounts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    # The connected Gmail address (also the From address for sent mail).
    email_address = Column(String, nullable=False)

    # OAuth tokens, encrypted at rest. refresh_token is nullable because Google
    # only returns it on the first consent; on re-consent we keep the existing one
    # if a new one is not supplied.
    access_token_enc = Column(Text, nullable=False)
    refresh_token_enc = Column(Text, nullable=True)
    token_expiry = Column(DateTime(timezone=True), nullable=True)
    scopes = Column(String, nullable=True)

    connected_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    user = relationship("User", back_populates="gmail_account")
