# Security

Current posture, and the specific defects Stage 16 closed. Please read the
"Fixed in Stage 16" section before changing anything in `app/api/routes/auth.py`
— several of those bugs were introduced by well-meaning convenience code.

---

## Authentication

JWT bearer tokens, HS256, signed with `SECRET_KEY`. The token **subject is the
user's email address**, not the id. That has a consequence worth knowing: any
flow that changes the email invalidates the user's own token, so those flows must
mint and return a replacement (`/api/settings/account/verify` does this).

Tokens carry `exp`, `iat`, and a non-standard `iat_ms`. `User.sessions_valid_from`
revokes every token issued before a given instant ("log out of all devices"). The
comparison is done in **milliseconds** deliberately: second precision cannot
distinguish a revoke from a login in the same second, which would either leave a
~1s window where revocation silently doesn't apply, or invalidate the very token
the flow just issued.

Passwords are hashed with bcrypt (`app/utils/security.py`). Note bcrypt silently
truncates at 72 bytes, while the schema permits `max_length=100`.

Sessions are revoked on:

- `POST /api/settings/logout-all`
- `PUT /api/settings/password` — the route calls `logout_all` and returns a fresh
  token, so the caller's own device stays signed in
- `POST /api/auth/reset-password` — added in Stage 16

## Authorization

Every repository scopes its queries by `user_id`. `JDMatchRepository` is the one
exception: it scopes by `resume_id`/`jd_id` only. That is not currently
exploitable, because every caller derives those ids from an already user-scoped
lookup — but it is the one place where adding a row without care would create an
IDOR. Scope it if you touch it.

## Rate limiting

`app/middleware/rate_limit.py`, applied as a route dependency.

| Endpoint | Budget |
| --- | --- |
| `POST /api/auth/login` | 10 / 5 min |
| `POST /api/auth/verify-email` | 10 / 5 min |
| `POST /api/auth/reset-password` | 10 / 5 min |
| `POST /api/auth/forgot-password` | 5 / 15 min |
| `POST /api/auth/resend-otp` | 5 / 15 min |
| `POST /api/auth/signup` | 5 / hour |

**Counters are per-process and in-memory.** With multiple workers or replicas the
effective limit is roughly `limit x workers`. This is a real weakening and is
documented rather than hidden — but a 5x-loosened bound still converts unbounded
brute force into a bounded, slow, noisy attack. Move to a shared Redis backend
before scaling past one instance; call sites won't change.

Clients are bucketed by `X-Forwarded-For` (first hop) or the peer address. That
header is spoofable, so this stops casual and scripted abuse, not a distributed
adversary.

## File uploads

Solid, and worth preserving as-is:

- Extension allowlist **and** magic-byte verification (`%PDF`, `PK\x03\x04`)
- Size caps enforced by streaming reads, not after buffering
- Storage keys are server-generated UUIDs; the user's filename never reaches the
  filesystem. `LocalStorageBackend._abs_path` re-validates containment, so path
  traversal is structurally impossible rather than filtered
- Parsing is fully in-memory (`io`/`zipfile`), so there are no temp files and no
  cleanup gap

## Configuration

`Settings.validate()` runs at startup and **refuses to boot in production** on:

- a placeholder or missing `SECRET_KEY`, or one shorter than 32 chars
- a missing `DATABASE_URL`
- an empty or wildcard `CORS_ORIGINS`
- `SQL_ECHO` left on

It raises rather than warns. A production app that boots looking healthy while
every token on it is forgeable is strictly worse than one that fails loudly.

## Logging

`app/core/logging.py` redacts fields whose names look like credentials
(`password`, `token`, `otp`, `secret`, `authorization`, …). The filter only sees
values passed via `extra=` — a secret interpolated into the message string is
invisible to it. Don't put one there.

OTP codes are echoed to the console **only** when `ENVIRONMENT != production`.

---

## Fixed in Stage 16

| Severity | Issue | Fix |
| --- | --- | --- |
| **Critical** | `/api/auth/verify-email` returned a valid bearer token for **any verified account** without checking the OTP — one unauthenticated request, full account takeover | The `is_verified` branch now returns 400. Verified users authenticate via `/login`. |
| **Critical** | `SECRET_KEY` was the literal placeholder `change_this_later` — every token forgeable by anyone who read the public default | Rotated to a generated 86-char key; `Settings.validate()` refuses to boot on a placeholder. |
| **Critical** | OTP codes and email addresses printed to stdout unconditionally, **before** the provider check — every production reset code landed in the logs | Gated on `ENVIRONMENT != production`. |
| **High** | No rate limiting anywhere. `/forgot-password` reset `otp_attempts` to 0, so the 5-guess cap could be refreshed forever → unbounded brute force over a 10⁶ space | Per-endpoint limiter on the whole auth surface. |
| **High** | OTPs generated with `random.randint` (Mersenne Twister — state recoverable from observed outputs, so codes were predictable) | `secrets.randbelow`, zero-padded, using the full 10⁶ space. |
| **High** | `allow_origins=["*"]` with `allow_credentials=True` | Explicit allowlist from `CORS_ORIGINS`. |
| **High** | `/auth/reset-password` left pre-reset tokens valid — the attacker kept access after the victim reset | Stamps `sessions_valid_from`. |
| **Medium** | OTP compared with `!=` (timing-unsafe) | `secrets.compare_digest`. |
| **Medium** | `/verify-email` and `/reset-password` didn't check `is_active`; reset also sets `is_verified`, making it a side door into a disabled account | Both check `is_active`. |
| **Medium** | Zero exception handlers — any uncaught error became a bare 500 with a traceback on stderr and no log record | Handlers registered; consistent body with a `request_id`. |
| **Medium** | 0-byte `app/core/security.py` shadowing the real `app/utils/security.py` | Deleted. |

Each of these has a regression test in `backend/tests/suite/test_auth_security.py`,
runnable with `pytest -m security`. The `/verify-email` tests were verified to
fail against the vulnerable code before the fix landed — please don't relax an
assertion to make a refactor pass; the assertion *is* the security property.

---

## Known gaps

See [known-limitations.md](known-limitations.md) for the full list. The security-relevant ones:

- Rate-limit counters are per-process (above)
- User enumeration: signup, login, and forgot-password return distinguishable
  responses for known vs unknown addresses
- One `otp_code` column backs both email verification and password reset, so a
  code issued by one flow is accepted by the other
- Password policy is 6 characters with no complexity requirement
- `email` fields are typed `str`, not `EmailStr`, so signup/login do no format
  validation
- CSV formula injection: contact export writes `=`/`+`/`-`/`@` prefixes unescaped
- No CSRF tokens — not currently needed, since auth is a `Authorization` header
  rather than a cookie, but revisit if that changes
