# Known limitations

Things that are deliberately not done, or done partially, as of Stage 16. Each
entry says what the limit is and what it would take to lift it — so the next
person doesn't rediscover it the hard way.

---

## Stage 17 blockers

Three things had to be resolved before deployment. Two are now done in Stage 17;
the third is an operational step that only the deployer can complete.

1. **Storage — RESOLVED.** `SupabaseStorageBackend` is now implemented in
   `app/services/storage.py` (a private bucket, service-role key server-side), and
   `supabase` is in `requirements.txt` (imported lazily so local/test runs don't
   need it). Set `STORAGE_BACKEND=supabase` in production so uploads survive
   redeploys; `local` remains development-only and still loses files on redeploy.
2. **CI — RESOLVED.** `.github/workflows/ci.yml` runs the full backend suite, the
   frontend lint/test/build, and — most importantly — `alembic upgrade head`
   (plus a downgrade/upgrade round-trip) against a real Postgres service, so a
   broken migration is caught in CI instead of on deploy day.
3. **Email must be configured or auth is dead** — still open, by nature. With no
   `RESEND_API_KEY` the provider falls back to a mock that reports every send as
   successful while delivering nothing, so no user could ever verify an address or
   reset a password. `Settings.validate()` refuses a production boot in this state.
   This one cannot be closed in the repo — the deployer must set a real
   `RESEND_API_KEY` and a verified `MAIL_FROM`, then confirm `/health` reports
   `EMAIL_PROVIDER=resend` (not `dev`) before letting a real user near it.

---

## Verified by review only, not executed

Stage 16 asked for browser and device testing. These were **not** run — the
environment had no browsers or devices to drive, and reporting them as passing
would be a lie. They remain genuinely open:

- **Cross-browser testing** (Chrome, Edge, Firefox, Safari, mobile). The app uses
  no exotic APIs and Vite targets baseline-modern browsers, so it is *likely*
  fine — but nobody has looked.
- **Responsive testing** on real desktop/tablet/mobile/large screens. Tailwind
  breakpoints are used throughout; again, unverified by eye.
- **Screen-reader testing** (VoiceOver/NVDA). Some automated a11y checks exist
  (`src/pages/Signup.a11y.test.jsx`) but no assistive tech has been driven.

A manual checklist for these lives in [testing-checklist.md](testing-checklist.md).

## Accessibility

- **22 `<label>` elements across 9 files still have no `htmlFor`**, so their
  captions are invisible to screen readers. Fixed so far: `Login`, `Signup`,
  `ForgotPassword`, `ResetPassword`. Remaining: `Profile.jsx` (4),
  `TemplateEditor.jsx` (3), `SchedulerCard.jsx` (3), `JDUploadCard.jsx` (2),
  `ImportDialog.jsx` (2), `ATSChecker.jsx`, `ProfileSection.jsx`,
  `ContactForm.jsx`, `NotesEditor.jsx`, plus one in `ResetPassword.jsx` whose
  control has no `id`. Each needs `htmlFor` pointing at the input's existing id.
  Find them with:
  ```bash
  grep -rn --include="*.jsx" "<label" src/ | grep -v htmlFor | grep -v "\.test\."
  ```
- Colour contrast has not been measured.

## Rate limiting

Counters are in-process. With multiple workers the effective limit is
`limit x workers`. Needs a shared backend (Redis) before horizontal scaling. See
[security.md](security.md#rate-limiting).

## Performance

Identified by audit, **not yet fixed** — these are correctness-preserving
optimisations, deferred so Stage 16 could land the security work first:

- **`JobService.list_jobs`** loads every JD (including full `jd_text`) into
  memory, serialises all of them, then paginates the Python list. The `page_size`
  clamp applies to the slice, not the query. `AnalyticsStatsService._all_jobs`
  then *pages through* that, re-running the unbounded query per page.
- **Analytics/trends** fetch entire tables (`ats_score_reports`, `applications`,
  `email_logs`) as ORM objects and filter in Python. `email_logs` grows forever,
  one row per email sent. Narrowing the date filter makes it *slower*, not
  faster. `ApplicationRepository.summary` shows the right shape (`GROUP BY`).
- **Duplicate queries per request**: `ResumeRepository.get_active` fires 3x on
  `GET /api/dashboard` and 4x+ on `GET /api/analytics`.
- **N+1** in `CampaignService._run`: `config_repo.get(user_id)` runs once per
  contact, up to 1000 times, inside a synchronous request.
- **`GET /api/resume`** has no pagination at all.
- `func.lower(col)` in queries/sorts (`job_repository`, `contact_repository`,
  `resume_repository`, `dashboard_service`) means no plain index can be used;
  Postgres needs a functional index or `citext`. `ix_email_contacts_email` is
  dead weight for `get_by_email` for exactly this reason.

## Database

- **Model/migration drift.** `resumes.user_id` is declared `index=True` on the
  model but no migration creates `ix_resumes_user_id`, so on a migrated database
  every `WHERE resumes.user_id = ?` is a sequential scan — and that runs on
  nearly every dashboard, analytics and job request. `email_templates.user_id` is
  missing only its (redundant) index; the unique constraint does exist, via
  `d4e5f6a7b8c9`. The drift is invisible locally because `create_all` builds the
  schema from the models, so it only appears on a database that was actually
  migrated.

  Two things previously believed to be drift are **not**, and are recorded here so
  nobody re-investigates: `uq_jd_matches_resume_jd` is created by `f0a1b2c3d4e5`,
  and `email_contacts.status` is made `NOT NULL` by `c3d4e5f6a7b8`. See
  [database/schema.md](database/schema.md) for the full comparison.
- **No sort indexes.** Every list endpoint orders by an unindexed column
  (`applications.applied_date`, `resumes.created_at`, …). The right shape is
  composite: `(user_id, applied_date DESC)`.
- `email_logs.contact_id` is an unindexed FK with `ON DELETE SET NULL`, so
  deleting a contact scans the table. `ContactService.bulk_delete` can trigger
  hundreds of those.
- **Migrations target Postgres and cannot be validated on SQLite** — revision
  `c7d8e9f0a1b2` uses `ALTER COLUMN ... DROP DEFAULT`. Tests use `create_all` and
  never exercise migrations at all, so a broken migration passes CI and fails on
  deploy. Test a revision against a hand-built old schema instead.

## Error handling

- The global exception handlers are a **safety net added alongside**, not a
  replacement for, the existing per-route handling. 46 `except ResumeServiceError`
  blocks and 7 byte-identical `_handle` helpers remain across the route modules;
  they now duplicate the global handler. Removing them is safe but is pure churn
  with regression risk, so it was left alone.
- The shared domain error is still called `ResumeServiceError` and still lives in
  `app/services/resume_service.py`, despite being raised by contacts, jobs,
  email, settings, analytics, and applications. Renaming touches every service.
- `ContactImportError` is the one domain error the service layer doesn't
  translate — `app/api/routes/contacts.py` maps `kind` → status itself, unlike
  every sibling error.
- `StorageError` carries no `status_code`/`detail`, so each call site hand-rolls
  its own mapping.
- `EmailService.send_*` returns a bool that **every caller ignores**
  (`auth.py`, `profile_service.py`), so a failed OTP send is indistinguishable
  from a successful one and the user is told to check an inbox that will never
  receive anything.
- `app/api/routes/resume.py:123` catches bare `Exception` around the auto-ATS
  scan and passes. A permanently broken ATS pipeline would be entirely silent.

## Auth

- User enumeration via distinguishable signup/login/forgot-password responses.
- One `otp_code` column serves both email verification and password reset, so the
  flows are not domain-separated.
- Password policy: 6 characters, no complexity. bcrypt truncates at 72 bytes
  while the schema allows 100.
- `email` typed as `str`, not `EmailStr`, on the auth schemas — no format
  validation. (`profile_service` *does* regex-validate on email change, so the
  codebase disagrees with itself.)

## Testing

- Frontend coverage is thin: `ProtectedRoute`, `authService`, the `Login` form,
  and `Signup` accessibility. No tests for the dashboard, analytics, contacts,
  or email UIs.
- No end-to-end tests. Nothing drives a real browser against a real backend.
- No load or performance testing.
- Migrations are untested (above).

## Operations

- No metrics endpoint (`/metrics`, Prometheus). Request timing is logged but not
  aggregated.
- No error-monitoring integration (Sentry or equivalent). The catch-all handler
  is the hook point.
- Backups are documented but not automated — see
  [deployment/README.md](deployment/README.md#backup--recovery).
