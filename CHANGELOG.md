# Changelog

All notable changes to Career SaaS are recorded here. This project adheres to
[Semantic Versioning](https://semver.org/).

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
