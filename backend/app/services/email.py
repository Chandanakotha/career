"""Transactional email for the auth flows (verification + password reset).

Cold-email campaigns use ``app/services/providers`` instead; this module only
carries the two OTP messages.

Delivery is best-effort by design — a Resend outage must not take signup down —
so both senders return a bool rather than raising. Callers are expected to check
it: a swallowed failure means the user is told to check an inbox that will never
receive anything.
"""

from __future__ import annotations

import resend

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Values that mean "no key configured" rather than a real credential.
_PLACEHOLDER_KEYS = {"", "your-resend-api-key-here", "your_resend_api_key_here"}

_OTP_EXPIRY_MINUTES = 10


def _resend_key() -> str | None:
    """The configured Resend key, or None when only a placeholder is present."""
    key = (settings.RESEND_API_KEY or "").strip()
    return None if key in _PLACEHOLDER_KEYS else key


def _echo_otp_to_console(purpose: str, email: str, otp_code: str) -> None:
    """Prints an OTP locally so development works without an email provider.

    Hard-gated on ENVIRONMENT != production. This previously ran unconditionally
    and before the provider check, which meant every real password-reset code was
    written to stdout in plaintext next to the address it belonged to — a full
    account-takeover primitive for anyone with log access.
    """
    if settings.is_production:
        return
    print("\n" + "=" * 50)
    print(f" {purpose} EMAIL MOCK (development only)")
    print(f" To:      {email}")
    print(f" Code:    {otp_code}")
    print(f" Expiry:  {_OTP_EXPIRY_MINUTES} Minutes")
    print("=" * 50 + "\n")


def _send(subject: str, email: str, html: str, *, event: str) -> bool:
    key = _resend_key()
    if not key:
        # No provider configured: development mock. The code was already echoed
        # to the console, so the flow is completable locally.
        logger.info("email mocked (no provider configured)", extra={"event": event})
        return True

    try:
        resend.api_key = key
        resend.Emails.send({
            "from": settings.MAIL_FROM,
            "to": [email],
            "subject": subject,
            "html": html,
        })
    except Exception:
        # exc_info carries the traceback to the log; the exception is not
        # returned to the caller, who only needs to know delivery failed.
        logger.exception("email dispatch failed", extra={"event": event})
        return False

    logger.info("email sent", extra={"event": event})
    return True


def _otp_block(otp_code: str) -> str:
    return f"""
                    <div style="font-size: 24px; font-weight: bold; letter-spacing: 2px; padding: 10px; background-color: #f4f4f4; display: inline-block; border-radius: 3px;">
                        {otp_code}
                    </div>"""


class EmailService:
    @staticmethod
    def send_otp_email(email: str, otp_code: str) -> bool:
        """Sends the 6-digit signup verification code. True when dispatched."""
        _echo_otp_to_console("OTP VERIFICATION", email, otp_code)
        return _send(
            "Verify Your Email Address",
            email,
            f"""
                <div style="font-family: sans-serif; padding: 20px; border: 1px solid #eee; border-radius: 5px;">
                    <h2>Verify Your Email</h2>
                    <p>Thank you for signing up. Please use the following 6-digit verification code to complete your registration:</p>{_otp_block(otp_code)}
                    <p>This code will expire in {_OTP_EXPIRY_MINUTES} minutes. If you did not request this code, please ignore this email.</p>
                </div>
                """,
            event="otp_verification",
        )

    @staticmethod
    def send_password_reset_email(email: str, otp_code: str) -> bool:
        """Sends the 6-digit password-reset code. True when dispatched."""
        _echo_otp_to_console("PASSWORD RESET", email, otp_code)
        return _send(
            "Reset Your Password",
            email,
            f"""
                <div style="font-family: sans-serif; padding: 20px; border: 1px solid #eee; border-radius: 5px;">
                    <h2>Reset Your Password</h2>
                    <p>We received a request to reset your password. Use the following 6-digit verification code to perform the reset:</p>{_otp_block(otp_code)}
                    <p>This code will expire in {_OTP_EXPIRY_MINUTES} minutes. If you did not request a password reset, please ignore this email.</p>
                </div>
                """,
            event="password_reset",
        )
