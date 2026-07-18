"""Email provider abstraction (Stage 12).

The campaign system talks to an abstract :class:`EmailProvider` and never calls a
vendor SDK directly, so a new provider can be added by implementing this one
interface and flipping ``settings.EMAIL_PROVIDER`` — no changes to the campaign,
queue, retry or logging layers.

Providers:
  * ``ResendEmailProvider`` — real sending via Resend.
  * ``DevEmailProvider``    — mock used for local dev / tests. Succeeds by default,
    but deterministically *fails* for addresses whose local part starts with
    ``fail`` or whose domain is ``invalid.test`` so failure paths are testable.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.config import settings

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


@dataclass
class SendResult:
    success: bool
    provider_response: str | None = None
    error: str | None = None


class EmailProvider(ABC):
    name: str = "base"

    @abstractmethod
    def send(self, to: str, subject: str, html: str, from_name: str | None = None) -> SendResult:
        """Send one email. Must never raise — return a SendResult instead.

        ``from_name`` is the user's configured sender display name (Stage 15
        settings). The address itself always comes from provider configuration;
        the name only decorates it.
        """


class DevEmailProvider(EmailProvider):
    """Mock provider: logs to stdout and returns success (unless the address is
    designed to fail). No network calls."""

    name = "dev"

    def send(self, to: str, subject: str, html: str, from_name: str | None = None) -> SendResult:
        if not _EMAIL_RE.match(to or ""):
            return SendResult(False, error="Invalid recipient email address.")
        local = to.split("@")[0].lower()
        domain = to.split("@")[-1].lower()
        if local.startswith("fail") or domain == "invalid.test":
            return SendResult(False, error="Simulated provider failure.")
        response = f"dev-mock:{to}"
        if from_name:
            response = f"{response}:from={from_name}"
        return SendResult(True, provider_response=response)


class ResendEmailProvider(EmailProvider):
    """Real provider backed by Resend."""

    name = "resend"

    def __init__(self, api_key: str, mail_from: str) -> None:
        self.api_key = api_key
        self.mail_from = mail_from

    def _from_header(self, from_name: str | None) -> str:
        """Build the From header, decorating the configured address with a name.

        The name is user-supplied, so CR/LF and quotes are stripped — they would
        otherwise let a sender name inject extra mail headers. If MAIL_FROM is
        already in "Name <addr>" form it is used verbatim.
        """
        name = "".join(c for c in (from_name or "") if c not in '\r\n"<>').strip()
        if not name or "<" in self.mail_from:
            return self.mail_from
        return f"{name} <{self.mail_from}>"

    def send(self, to: str, subject: str, html: str, from_name: str | None = None) -> SendResult:
        if not _EMAIL_RE.match(to or ""):
            return SendResult(False, error="Invalid recipient email address.")
        try:
            import resend
            resend.api_key = self.api_key
            response = resend.Emails.send({
                "from": self._from_header(from_name),
                "to": [to],
                "subject": subject,
                "html": html,
            })
            message_id = response.get("id") if isinstance(response, dict) else str(response)
            return SendResult(True, provider_response=str(message_id))
        except Exception as exc:  # noqa: BLE001 - never propagate a provider error
            return SendResult(False, error=f"Resend error: {exc}")


_provider: EmailProvider | None = None


def get_email_provider() -> EmailProvider:
    """Return the process-wide provider selected by configuration."""
    global _provider
    if _provider is None:
        if settings.EMAIL_PROVIDER == "resend" and settings.RESEND_API_KEY:
            _provider = ResendEmailProvider(settings.RESEND_API_KEY, settings.MAIL_FROM)
        else:
            _provider = DevEmailProvider()
    return _provider


def set_email_provider(provider: EmailProvider | None) -> None:
    """Override the provider (used by tests)."""
    global _provider
    _provider = provider
