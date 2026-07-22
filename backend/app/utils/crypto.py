"""Authenticated encryption for secrets at rest (Gmail OAuth tokens).

Google OAuth access/refresh tokens are stored in the database, so they must not
sit there in plaintext. This module provides encrypt-then-MAC authenticated
encryption using only the Python standard library — no `cryptography`/`pynacl`
dependency, which keeps the test suite and constrained build environments working
without an extra native wheel.

Construction (per value):
  * Two independent 256-bit keys are derived from ``GMAIL_TOKEN_ENCRYPTION_KEY``
    (falling back to ``SECRET_KEY``) via SHA-256 with distinct domain-separation
    prefixes — one for the keystream, one for the MAC.
  * A random 16-byte nonce seeds an HMAC-SHA256 counter-mode keystream; the
    plaintext is XORed with it.
  * The whole record (version ‖ nonce ‖ ciphertext) is authenticated with
    HMAC-SHA256 under the MAC key and checked in constant time on decrypt.

This is a sound AEAD-equivalent for protecting tokens at rest given a strong key;
it is deliberately simple and dependency-free rather than a general-purpose
crypto library. Rotating the key invalidates stored tokens (users reconnect).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from app.core.config import settings

_VERSION = b"v1"
_NONCE_LEN = 16
_TAG_LEN = 32


def _base_key() -> bytes:
    key = (settings.GMAIL_TOKEN_ENCRYPTION_KEY or settings.SECRET_KEY or "").encode("utf-8")
    if not key:
        raise ValueError("No encryption key configured (SECRET_KEY/GMAIL_TOKEN_ENCRYPTION_KEY).")
    return key


def _keys() -> tuple[bytes, bytes]:
    base = _base_key()
    enc_key = hashlib.sha256(b"gmail-token-enc:" + base).digest()
    mac_key = hashlib.sha256(b"gmail-token-mac:" + base).digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hmac.new(enc_key, nonce + counter.to_bytes(8, "big"), hashlib.sha256).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_token(plaintext: str) -> str:
    """Encrypt a secret string, returning a urlsafe-base64 record."""
    enc_key, mac_key = _keys()
    nonce = secrets.token_bytes(_NONCE_LEN)
    data = (plaintext or "").encode("utf-8")
    ciphertext = bytes(a ^ b for a, b in zip(data, _keystream(enc_key, nonce, len(data))))
    tag = hmac.new(mac_key, _VERSION + nonce + ciphertext, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(_VERSION + nonce + tag + ciphertext).decode("ascii")


def decrypt_token(token: str) -> str:
    """Decrypt a record produced by :func:`encrypt_token`.

    Raises ``ValueError`` on tampering, a wrong key, or a malformed record.
    """
    try:
        raw = base64.urlsafe_b64decode((token or "").encode("ascii"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError("Malformed encrypted token.") from exc

    header = len(_VERSION) + _NONCE_LEN + _TAG_LEN
    if len(raw) < header or raw[: len(_VERSION)] != _VERSION:
        raise ValueError("Malformed or unsupported encrypted token.")

    offset = len(_VERSION)
    nonce = raw[offset:offset + _NONCE_LEN]
    offset += _NONCE_LEN
    tag = raw[offset:offset + _TAG_LEN]
    offset += _TAG_LEN
    ciphertext = raw[offset:]

    enc_key, mac_key = _keys()
    expected = hmac.new(mac_key, _VERSION + nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, tag):
        raise ValueError("Token authentication failed (tampered or wrong key).")

    data = bytes(a ^ b for a, b in zip(ciphertext, _keystream(enc_key, nonce, len(ciphertext))))
    return data.decode("utf-8")
