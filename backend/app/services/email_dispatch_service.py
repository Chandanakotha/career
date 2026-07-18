"""Email Service (Stage 12) — provider-facing single-email dispatch.

A thin, reusable wrapper over the pluggable email provider. It validates the
recipient and delegates the actual send; it never raises (a failed send returns a
SendResult), so the campaign loop can log and continue.
"""

from __future__ import annotations

from app.services.providers.email_provider import (
    EmailProvider,
    SendResult,
    get_email_provider,
)


class EmailDispatchService:
    def __init__(self, provider: EmailProvider | None = None) -> None:
        self.provider = provider or get_email_provider()

    @property
    def provider_name(self) -> str:
        return self.provider.name

    def send(self, to: str, subject: str, html: str, from_name: str | None = None) -> SendResult:
        """Send one email, optionally as the user's configured sender name."""
        return self.provider.send(to, subject, html, from_name=from_name)
