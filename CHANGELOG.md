# Changelog

All notable changes to Career SaaS are recorded here. This project adheres to
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- **Demo mode** at `/demo`, with a button on the login page. It needs no account and
  no server: answers recorded from the real backend are served by the browser.
- A clear message on the login page when the server cannot be reached.

### Removed

- The Resume Builder page, which was only a placeholder.
- **All email / Resend dependency.** This app now sends no email and needs no mail
  service. Signup email verification is gone — accounts are active immediately and
  signup returns a session token. Removed endpoints: `POST /api/auth/verify-email`,
  `/api/auth/resend-otp`, and the legacy email `POST /api/auth/forgot-password` +
  `/api/auth/reset-password` (superseded by recovery codes). Deleted
  `app/services/email.py` (`EmailService`), dropped `resend` from
  `requirements.txt`, and removed the `RESEND_API_KEY` requirement from
  `Settings.validate()` (production now boots with no mail config). The frontend
  `VerifyEmail` page/route was deleted; `login` no longer gates on `is_verified`.
- **Settings email change is now email-free.** It is a single, password-authorized
  step that updates the address immediately and revokes old sessions (removed the
  OTP-to-new-address flow and the `/api/settings/account/verify` +
  `/api/settings/account/pending` endpoints).
- **Unused OTP columns on `users`.** With signup verification and email-based reset
  gone, `otp_code`, `otp_expiry`, `otp_attempts` and `pending_email` had no reader
  or writer left. Migration `e1f2a3b4c5d6` drops all four (reversible). The
  `User` model, the settings/profile responses, the data-export exclude list, and
  the `make_user` test factory were updated to match. `is_verified` and
  `recovery_code_hash` are unaffected. As a side effect the data export now also
  excludes `recovery_code_hash`, which was previously included.

### Added

- **Email-free password recovery (recovery codes).** Signup now issues a one-time
  recovery code (bcrypt-hashed at rest, shown once in the UI). New endpoints
  `POST /api/auth/recovery/verify` → short-lived reset token →
  `POST /api/auth/recovery/reset` (rotates the code and revokes all sessions), plus
  `POST /api/auth/recovery/regenerate` for signed-in users. No email is sent for
  password reset. Migration `d1e2f3a4b5c6` adds `users.recovery_code_hash`. The
  Forgot/Reset Password pages and Signup now use this flow.
- **Cold email sending via the user's own Gmail (Google OAuth + Gmail API).** New
  `gmail_accounts` table (migration `d2e3f4a5b6c7`) storing OAuth tokens encrypted
  at rest (stdlib HMAC encrypt-then-MAC, no new crypto dependency). New
  `GmailEmailProvider`, `GmailOAuthService`, and `/api/gmail`
  `connect`/`callback`/`status`/`disconnect` routes. The campaign send/retry
  pipeline now dispatches through the connected Gmail; with no Gmail connected,
  cold sending is blocked (Resend is never used for cold email; the dev mock is
  still allowed locally/in tests). Frontend adds a Connect-Gmail card on the
  campaign page.
- **Bulk-send count.** A "number of emails to send" selector (10/25/50/100/All) on
  the campaign page, backed by an optional `limit` on `POST /api/email/send`
  (capped by the daily limit). Existing pause/resume/stop, progress, and logs are
  unchanged.

### Changed

- Password reset no longer sends an email OTP; the old `/api/auth/forgot-password`
  and `/api/auth/reset-password` endpoints remain for backward compatibility but
  the UI uses recovery codes. Signup email verification is unchanged (still Resend).
- `httpx` is now a runtime dependency (Gmail OAuth + send); documented in
  `requirements.txt`. New env vars: `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`,
  `GOOGLE_OAUTH_REDIRECT_URI`, `FRONTEND_URL`, `GMAIL_TOKEN_ENCRYPTION_KEY`.

## [1.0.0] — 2026-07-16

First production-ready release. Stages 1–16 built the product; Stage 17 made the
repository deployable and cut this release.

### Product (Stages 1–16)

- **Authentication** — signup, email verification by OTP, login, password reset,
  and bulk session revocation (millisecond-precise, via the `iat_ms` claim).
- **Resume management** — PDF/DOCX upload, preview, download, rename, active resume.
- **ATS** — compatibility checks and scoring with PDF reports and history.
- **Job descriptions** — upload, parse, analyse, and match against a resume.
- **Application tracker** — status, notes, search, filters, sorting, pagination.
- **Contacts** — CSV/XLSX import/export, deduplication, bulk actions.
- **Cold email campaigns** — templates, scheduling, daily limits, retries, logs.
- **Dashboard & analytics** with data export.
- **Settings** — profile, photo, preferences, notifications, export, deletion.

### Stage 17 — deployment & launch readiness

- **Supabase storage backend implemented** (`app/services/storage.py`). Uploads
  now survive redeploys via a private Supabase bucket; `STORAGE_BACKEND=supabase`
  no longer raises. The `supabase` client is imported lazily so local/test runs
  don't require it. `supabase` added to `requirements.txt`.
- **Continuous integration** (`.github/workflows/ci.yml`): backend test suites,
  frontend lint/test/build, and — new — `alembic upgrade head` plus a
  downgrade/upgrade round-trip against a real Postgres service, closing the gap
  where migrations were never exercised by the create_all-based test suites.
- **Platform configuration**: `render.yaml` (backend Blueprint — build, pre-deploy
  migration, uvicorn start, `/health/ready` probe, env vars with generated
  `SECRET_KEY` and `sync: false` secrets) and `frontend/vercel.json` (Vite SPA
  rewrites, hashed-asset caching, baseline security headers).
- **Repository hygiene**: MIT `LICENSE` filled in, root `.gitignore` de-duplicated
  and extended (stray `backend/node_modules`, production env files), issue and PR
  templates, `frontend/.env.production.example`, `backend/.python-version`.
- **Documentation** updated to match reality: deployment guide, architecture
  overview (storage section), known-limitations (Stage 17 blockers), and this
  changelog.

### Security posture (carried from Stage 16)

- `Settings.validate()` refuses to boot in production on a placeholder
  `SECRET_KEY`, empty/wildcard `CORS_ORIGINS`, `SQL_ECHO=true`, or unconfigured
  email.
- Fixed an unauthenticated account-takeover in `/api/auth/verify-email`.
- JWT auth, bcrypt password hashing, per-endpoint rate limiting, structured
  logging with credential redaction, and consistent error shapes.

### Known limitations at 1.0.0

Carried forward and tracked in
[docs/known-limitations.md](docs/known-limitations.md). The load-bearing ones:

- **Email is an operational prerequisite, not a code fix.** Without a real
  `RESEND_API_KEY` + verified `MAIL_FROM`, OTP delivery is a silent no-op and
  auth is effectively dead. Configure it and confirm `/health` shows the `resend`
  provider before real users arrive.
- Rate-limit counters are in-process, so the effective limit scales with worker
  count; a shared Redis backend is the fix before horizontal scaling.
- Several documented, non-correctness performance issues (unbounded analytics
  queries, `JobService.list_jobs` paginating in Python, a `CampaignService` N+1)
  are deferred.
- Cross-browser, responsive, and screen-reader testing were reviewed but not
  driven on real devices; 22 `<label>`s across 9 files still lack `htmlFor`.

[1.0.0]: https://semver.org/
