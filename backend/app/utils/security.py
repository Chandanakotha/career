import secrets

import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Union, Any
from app.core.config import settings

# Alphabet for recovery codes: uppercase letters + digits, with the visually
# ambiguous characters removed (no 0/O, 1/I/L). 16 characters from this 32-symbol
# set is ~80 bits of entropy — infeasible to brute force even without a per-user
# attempt lock, so the recovery endpoints rely on this entropy plus the existing
# per-IP rate limit rather than a lockout counter that an attacker could trip to
# grief a victim.
_RECOVERY_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_RECOVERY_GROUPS = 4
_RECOVERY_GROUP_LEN = 4

# Purpose claim on the short-lived token minted after a recovery code is verified.
# The reset endpoint accepts a token only if this claim matches, so an ordinary
# session/access token can never be replayed to change a password.
_RECOVERY_TOKEN_PURPOSE = "pw_recovery_reset"


def generate_recovery_code() -> str:
    """Return a fresh, human-savable recovery code, e.g. ``A1B2-C3D4-E5F6-G7H8``.

    Uses ``secrets`` (not ``random``) so codes are unpredictable. The dashes are
    cosmetic; :func:`normalize_recovery_code` strips them so the user can type the
    code with or without them, in any case.
    """
    groups = [
        "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(_RECOVERY_GROUP_LEN))
        for _ in range(_RECOVERY_GROUPS)
    ]
    return "-".join(groups)


def normalize_recovery_code(code: str) -> str:
    """Canonicalize a user-entered recovery code for hashing/verification.

    Strips dashes, spaces and case so ``a1b2-c3d4`` and ``A1B2C3D4`` compare
    equal. The stored bcrypt hash is always of this normalized form.
    """
    return "".join(ch for ch in (code or "") if ch.isalnum()).upper()


def hash_recovery_code(code: str) -> str:
    """Hash a recovery code for storage (bcrypt hash of the normalized form)."""
    return hash_password(normalize_recovery_code(code))


def verify_recovery_code(code: str, stored_hash: str) -> bool:
    """Constant-time-ish check of a recovery code against its stored bcrypt hash."""
    if not stored_hash:
        return False
    return verify_password(normalize_recovery_code(code), stored_hash)


def create_recovery_reset_token(subject: Union[str, Any], expires_minutes: int = 15) -> str:
    """Mint a short-lived token authorizing exactly one password reset.

    Issued only after a recovery code has been verified, and carries a distinct
    ``purpose`` claim so it can never be an ordinary access token in disguise.
    """
    now = datetime.now(timezone.utc)
    to_encode = {
        "exp": now + timedelta(minutes=expires_minutes),
        "iat": now,
        "sub": str(subject),
        "purpose": _RECOVERY_TOKEN_PURPOSE,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_recovery_reset_token(token: str) -> Optional[str]:
    """Return the subject (email) of a valid recovery reset token, else ``None``.

    Returns ``None`` on any failure — bad signature, expiry, or a token that is
    valid but not minted for password recovery (wrong ``purpose``).
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except Exception:
        return None
    if payload.get("purpose") != _RECOVERY_TOKEN_PURPOSE:
        return None
    return payload.get("sub")


def hash_password(password: str) -> str:
    """
    Hashes a plain-text password using bcrypt.
    """
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain-text password against a hashed password.
    """
    pwd_bytes = plain_password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    try:
        return bcrypt.checkpw(pwd_bytes, hashed_bytes)
    except Exception:
        return False

def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    """
    Generates a JWT access token containing the subject.

    The token carries issued-at claims so sessions can be revoked in bulk:
    "logout from all devices" stamps ``User.sessions_valid_from``, and
    ``get_current_user`` rejects any token issued before that instant.

    ``iat`` is the standard claim, in whole seconds. ``iat_ms`` repeats it in
    milliseconds, because second precision is too coarse to revoke against: a
    token minted in the same second as a revocation is indistinguishable from one
    minted just before it, which would leave a window where "log out everywhere"
    silently doesn't.
    """
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode = {
        "exp": expire,
        "iat": now,
        "iat_ms": int(now.timestamp() * 1000),
        "sub": str(subject)
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt
