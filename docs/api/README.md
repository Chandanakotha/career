# Career API Reference

Backend API for the Career SaaS platform. FastAPI, served from `backend/app`, mounted as `app` in `app/main.py` (title "Career API", version 1.0.0).

## Base URL and interactive docs

In development the app runs on `http://localhost:8000`. Every application route lives under `/api`, except the health probes and the root banner.

| URL | What it is |
| --- | --- |
| `/docs` | Swagger UI — interactive, lets you send real requests |
| `/redoc` | ReDoc — reference rendering of the same spec |
| `/openapi.json` | The raw OpenAPI schema |

**Those three are generated from the code and are the authoritative source.** They are regenerated on every boot from the actual route signatures and Pydantic models, so they cannot drift from the implementation. This document is the orientation layer: it explains the cross-cutting rules (auth, error shape, rate limits) that the generated schema does not spell out, and gives you a map of which module owns what. When this document and `/openapi.json` disagree, `/openapi.json` is right and this document is stale.

The surface is 90 operations, including the unauthenticated `GET /` banner (`{"message": "Career Backend Running"}`) and the three health probes.

## Authentication

All authenticated requests carry a bearer token:

```
Authorization: Bearer <token>
```

A token comes from exactly two places: `POST /api/auth/login` and `POST /api/auth/verify-email`. Both return a `TokenResponse` — `access_token`, `token_type` ("bearer"), and the `user` object. Two settings routes also mint a replacement token, because they invalidate the caller's current one: `PUT /api/settings/password` and `POST /api/settings/account/verify`.

The token is a JWT signed with **HS256** (`ALGORITHM`, configurable) using `SECRET_KEY`. It expires after **30 minutes** by default (`ACCESS_TOKEN_EXPIRE_MINUTES`). There is no refresh token — when it expires, log in again.

**The JWT subject is the user's email address, not their id.** `sub` holds the email, and `get_current_user` resolves the user with a lookup on `User.email`. This is why changing an account's email address invalidates the caller's token and forces `POST /api/settings/account/verify` to issue a new one: the old token's subject no longer resolves to anybody.

Tokens also carry `iat` and `iat_ms` (issued-at in seconds and in milliseconds). **Revocation is in bulk, not per-token:** there is no blocklist of individual tokens. Instead, `User.sessions_valid_from` is stamped, and any token issued before that instant is rejected with 401 `"This session has been logged out. Please sign in again."` The stamp is set by `POST /api/settings/logout-all`, by `PUT /api/settings/password`, and by `POST /api/auth/reset-password`. `iat_ms` exists because whole-second `iat` is too coarse to compare against a revocation that happened in the same second; tokens carrying neither claim predate the feature and are honoured until they expire.

**Every `/api/*` endpoint requires authentication except the auth endpoints themselves.** The unauthenticated surface is:

- `POST /api/auth/signup`, `/verify-email`, `/resend-otp`, `/login`, `/forgot-password`, `/reset-password`
- `GET /health`, `/health/live`, `/health/ready`
- `GET /`

`GET /api/auth/me` is authenticated despite living under `/api/auth`. Everything else — resume, ats, jobs, applications, contacts, email, dashboard, analytics, settings — requires a token and is scoped to the calling user; there is no endpoint that addresses another user's data.

An inactive account (`is_active = false`) fails at the dependency with **400** `"Inactive user account"`, not 401 or 403 — worth knowing, because it is the one place where a valid, unexpired token still yields a 4xx that is not 401.

## Error shape

Every error leaves the API in one shape, regardless of which layer raised it (registered in `app/exceptions/handlers.py`):

```json
{
  "detail": "A user with this email address already exists.",
  "request_id": "a3f1c8e29b04"
}
```

`detail` is a user-facing string, safe to display. `request_id` correlates the response with the server logs — quote it in a bug report. It is omitted only if no id could be resolved.

**422 responses carry a third key.** FastAPI's default validation body is a nested list, so the handler flattens it into `detail` as `"field: message; field: message"` and keeps the raw Pydantic errors under `errors`:

```json
{
  "detail": "password: String should have at least 6 characters",
  "request_id": "a3f1c8e29b04",
  "errors": [
    {
      "type": "string_too_short",
      "loc": ["body", "password"],
      "msg": "String should have at least 6 characters",
      "input": "abc",
      "ctx": {"min_length": 6}
    }
  ]
}
```

Note the asymmetry: **only request-schema validation failures carry `errors`.** The service layer also raises 422 for domain validation (16 call sites — an unparseable resume, a malformed import row, an invalid status transition). Those arrive with the same 422 status and the standard two-key body, no `errors` array. Do not treat the presence of `errors` as guaranteed on a 422.

500 bodies never contain the underlying exception. The traceback goes to the logs; the client gets `"An unexpected error occurred. Please try again."` and the request id.

### Response headers

Every response — success or failure — carries:

| Header | Meaning |
| --- | --- |
| `X-Request-ID` | Correlation id. Echoed back if you send one, otherwise a generated 12-hex-char id. Matches `request_id` in the body. |
| `X-Response-Time-ms` | Server-side handling duration, e.g. `12.47`. Measured with a monotonic clock. |

Both are in the CORS `expose_headers` list, so browser JavaScript can read them cross-origin. `X-Request-ID` is also an accepted *request* header — pass your own to thread a trace through from the frontend or a load balancer.

### Status codes

| Code | Meaning here |
| --- | --- |
| 200 | Success. |
| 201 | Created — `POST /api/auth/signup`, `/api/resume/upload`, `/api/jobs/upload`, `POST /api/contacts`. |
| 400 | Bad request. Also the OTP failure code (wrong, expired, exhausted, or never issued), "already verified", and the inactive-account rejection from the auth dependency. |
| 401 | Missing, malformed, expired, or revoked token. Also `"Incorrect email or password."` on login, and a wrong password on the three password-guarded settings operations (change password, change email, delete account). |
| 403 | Authenticated (or credentials correct) but not permitted: unverified email on login, or a deactivated account on login / verify-email / reset-password. |
| 404 | Not found, or owned by another user — ownership failures are reported as 404 rather than 403, so the API does not confirm that another user's record exists. |
| 409 | Conflict with existing state: duplicate resume name, duplicate contact email, an email address already in use, a duplicate JD, or sending while the campaign is paused. |
| 413 | Upload too large: resume 10 MB, JD 5 MB, contact import 15 MB, profile photo 2 MB. |
| 422 | Request schema validation failure (carries `errors`), **or** domain validation failure from the service layer (no `errors`). |
| 429 | Rate limit exceeded — see below. Also returned after too many incorrect email-change OTP attempts. |
| 500 | Server fault. Detail is always generic; the cause is in the logs under this request's id. |
| 503 | `/health/ready` or `/health` when a hard dependency (the database) is down. Not returned by application routes. |

## Rate limits

Applied only to the unauthenticated auth surface, as route dependencies in `app/api/routes/auth.py`. Each endpoint gets its own bucket keyed by client address, so exhausting `/login` does not lock you out of `/forgot-password`.

| Endpoint | Budget | Why |
| --- | --- | --- |
| `POST /api/auth/login` | 10 per 5 min | Each attempt costs a bcrypt verification. |
| `POST /api/auth/verify-email` | 10 per 5 min | Guards a 10^6 code space against brute force. |
| `POST /api/auth/reset-password` | 10 per 5 min | Same code space, and it grants a password change. |
| `POST /api/auth/forgot-password` | 5 per 15 min | Sends mail. |
| `POST /api/auth/resend-otp` | 5 per 15 min | Sends mail. |
| `POST /api/auth/signup` | 5 per hour | Sends mail and creates a row. |

Exceeding a budget returns **429** with `{"detail": "Too many requests. Please wait a moment and try again.", "request_id": "..."}` and a **`Retry-After`** header holding the window length in seconds (300 or 900 or 3600). Clients should honour it rather than retrying blind.

Independently of these, an OTP is invalidated after **5 wrong guesses** and expires **10 minutes** after issue; both are enforced per-user in the handler, not per-IP, so they survive an attacker rotating addresses.

Two caveats, both real:

- **Counters are per-process and in-memory.** With multiple uvicorn workers or replicas, each holds its own counters, so the effective limit is roughly `budget x workers`. A shared Redis backend is the correct fix when this runs on more than one instance; call sites would not change.
- **The client key is best-effort.** It reads the first entry of `X-Forwarded-For`, falling back to the socket address. That header is spoofable by a direct caller, so this stops casual and scripted abuse, not a distributed adversary.

Set `RATE_LIMIT_ENABLED=false` to disable the whole mechanism (used by the test suite).

## Health endpoints

Three probes, all **unauthenticated** and all reporting *status only* — never a connection string, credential, or exception message, since an anonymous caller must not learn about internals. Failures are logged with the exception type only.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health/live` | Liveness. Returns `{"status": "ok"}` whenever the process can serve a request. Touches no dependency, so a database blip cannot get the container killed and restarted pointlessly. |
| GET | `/health/ready` | Readiness. Runs `SELECT 1`; **503 with `{"status": "not_ready"}` when the database is unreachable**, so a load balancer takes the instance out of rotation. |
| GET | `/health` | Full dependency report for humans and dashboards: `status`, `environment`, `uptime_seconds`, and `checks` for database, storage and email. |

`GET /health` returns 503 when any hard dependency is `down`. An unconfigured email provider is reported as `degraded`, not `down`, and **does not** fail the check — the app still serves every non-mail feature, and taking the site out of rotation over a missing API key would be worse than the outage it reports. The storage check actually writes and deletes a probe file, because an existing but read-only directory passes an `exists()` check and still fails every upload.

All three are excluded from the access log (they are polled every few seconds and would otherwise dominate it).

## Endpoint reference

Paths below omit the base URL. All are authenticated unless stated otherwise.

### auth — `/api/auth`

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/auth/signup` | Registers a new user and sends an email verification OTP. Returns 201 and the user; no token — verify first. Rate limited. *Unauthenticated.* |
| POST | `/api/auth/verify-email` | Verifies an email address with the registration OTP and returns a session token. Rejects an already-verified account (400) rather than minting a token for it. Rate limited. *Unauthenticated.* |
| POST | `/api/auth/resend-otp` | Regenerates a 6-digit code and emails it, resetting the attempt counter. Rate limited. *Unauthenticated.* |
| POST | `/api/auth/login` | Logs in an existing user and returns their session JWT. Stamps `last_login_at`. Rate limited. *Unauthenticated.* |
| POST | `/api/auth/forgot-password` | Starts the password reset flow by emailing a 6-digit OTP. Rate limited. *Unauthenticated.* |
| POST | `/api/auth/reset-password` | Resets the password if the OTP is valid, marks the account verified, and revokes every existing session. Rate limited. *Unauthenticated.* |
| GET | `/api/auth/me` | Returns the currently authenticated user. |

Payloads: `signup` takes `full_name` (1–100), `email`, `password` (6–100). `verify-email` takes `email` + `code` (exactly 6). `reset-password` takes `email` + `otp_code` (exactly 6) + `new_password` (6–100). `forgot-password` and `resend-otp` take `email` only.

### resume — `/api/resume`

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/resume/upload` | Upload a new resume (PDF or DOCX, max 10 MB), multipart with optional `resume_name`. Returns 201. Auto-runs an ATS scan when the user's `auto_run_ats` preference is on; a failed scan never fails the upload. |
| GET | `/api/resume` | List the current user's resumes. |
| GET | `/api/resume/{resume_id}` | Get metadata for a single resume. |
| PUT | `/api/resume/{resume_id}` | Rename a resume (`resume_name`, 1–150). |
| PUT | `/api/resume/{resume_id}/file` | Replace the file backing a resume, keeping its id and name. |
| PATCH | `/api/resume/{resume_id}/active` | Mark a resume active; all others become inactive. |
| DELETE | `/api/resume/{resume_id}` | Delete a resume and its stored file. |
| GET | `/api/resume/download/{resume_id}` | Download the file as an attachment. |
| GET | `/api/resume/preview/{resume_id}` | Preview in-browser. PDFs are served inline; DOCX cannot be rendered natively and is returned as an attachment. |

**`GET /api/resume` has no pagination** — it returns every resume the user owns, in one envelope of `total`, `active_resume_id`, `resumes`. There is no `page` or `page_size`; a user's resume count is small enough that paging it would be ceremony. It accepts `search` (matches resume name or file type) and `sort` (`newest | oldest | name_az | name_za`, defaulting to the user's saved preference).

The "active" resume is the implicit subject of the ATS and jobs modules — `POST /api/ats/score` and `POST /api/jobs/match` operate on it when no id is given.

### ats — `/api/ats`

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/ats/analyze` | Run ATS compatibility checks and return a report with no score. Body is optional; uses the active resume when no `resume_id` is given. |
| POST | `/api/ats/score` | Generate and store a scored ATS report. Reuses parsed data and an existing up-to-date report unless `force` is set. Body optional. |
| GET | `/api/ats/report/{resume_id}` | The most recent scored report for one of the user's resumes. |
| GET | `/api/ats/report/{resume_id}/pdf` | The latest scored report as a PDF download. |
| GET | `/api/ats/history/{resume_id}` | All past scored reports for a resume, newest first (summaries). |
| GET | `/api/ats/history/report/{report_id}` | One historical scored report by its id. |
| GET | `/api/ats/history/report/{report_id}/pdf` | One historical report as a PDF download. |

Both POST bodies accept `resume_id` (optional) and `force` (optional). Note the path asymmetry: `/report/{resume_id}` is keyed by **resume**, `/history/report/{report_id}` by **report**.

### jobs — `/api/jobs`

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/jobs/upload` | Store a job description from an uploaded file (TXT/PDF/DOCX, max 5 MB) or pasted `jd_text`, with optional `company_name` / `job_title`. Multipart. Returns 201. 400 if neither file nor text is given. |
| POST | `/api/jobs/match` | Match the active resume against all JDs, or the `jd_ids` given in the body. |
| GET | `/api/jobs` | List JDs with their match against the active resume. |
| GET | `/api/jobs/{jd_id}` | One JD with its match. |
| DELETE | `/api/jobs/{jd_id}` | Delete a JD and its matches. |
| GET | `/api/jobs/{jd_id}/analysis` | Detailed, evidence-based analysis of one JD against the active resume. |
| POST | `/api/jobs/{jd_id}/apply` | Mark a JD as applied. Creates an application record; idempotent. |
| DELETE | `/api/jobs/{jd_id}/apply` | Remove the application record for a JD (unmark applied). |

`GET /api/jobs` query params: `search` (company, title or keyword), `sort` (`score_desc | score_asc | newest | oldest | company | title`, default `newest`), `filter` (`90 | 80 | 70 | 60 | below60 | recommended | not_recommended`), `page` (≥1, default 1), `page_size` (**default 20, max 100**).

### applications — `/api/applications`

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/applications` | List the user's applications with server-side search/filter/sort/pagination, plus a summary. |
| GET | `/api/applications/search` | Search shortcut — same response shape, filtered by `q`. |
| GET | `/api/applications/{app_id}` | One application. |
| PUT | `/api/applications/{app_id}` | Update editable fields (status, job link, notes, company, title). |
| PATCH | `/api/applications/{app_id}/status` | Update the status only. |
| DELETE | `/api/applications/{app_id}` | Delete an application. |

**There is no create endpoint.** Applications are created only through `POST /api/jobs/{jd_id}/apply`, which keeps entries duplicate-free and tied to a JD.

`GET /api/applications` query params: `search`, `status` (`Applied | Waiting | Assessment | Interview | Offer | Selected | Rejected | Withdrawn | On Hold | All`), `company`, `job_title`, `date_from`, `date_to` (ISO dates), `sort`, `page` (≥1), `page_size` (**default 20, max 200**). Omitting `sort` or `status` falls back to the user's saved defaults; sending either explicitly — **including `status=All`** — overrides the preference. `GET /api/applications/search` takes `q`, `sort` (default `newest`), `page`, `page_size` (**default 20, max 200**) and no other filters.

### contacts — `/api/contacts`

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/contacts/import` | Import contacts from CSV/XLSX (max 15 MB). `strategy` form field handles duplicates: `skip` (default) / `replace` / `update`. Returns a per-row summary. |
| GET | `/api/contacts/export` | Export contacts as CSV or XLSX — all, filtered, or a selected id list. |
| POST | `/api/contacts/bulk` | Bulk delete or bulk status update for selected contacts. |
| POST | `/api/contacts` | Add a single contact. Returns 201. |
| GET | `/api/contacts` | List contacts with search/filter/sort/pagination, plus a summary. |
| GET | `/api/contacts/{contact_id}` | One contact. |
| PUT | `/api/contacts/{contact_id}` | Update a contact. |
| DELETE | `/api/contacts/{contact_id}` | Delete a contact. |

`GET /api/contacts` query params: `search`, `status` (`Not Mailed | Mailed | Failed | Invalid Email | All`), `company`, `job_title`, `date_from`, `date_to`, `sort` (default `newest`), `page` (≥1), `page_size` (**default 20, max 500**).

`GET /api/contacts/export` takes `format` (`csv` | `xlsx`, default `csv`; anything other than `xlsx` is treated as `csv`), `ids` (a **comma-separated string**, e.g. `?ids=3,7,11` — not repeated params; non-numeric entries are silently dropped), and the same filter set as the list endpoint.

`POST /api/contacts/bulk` takes `action` (`delete` | `status`), `ids`, and `status` (required when `action` is `status`, else 400). An unknown action is 400.

Import errors are mapped by kind: unsupported extension, empty file and invalid columns give 400; a corrupted file gives 422.

### email — `/api/email`

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/email/template` | The user's cold email template, or an empty one. |
| PUT | `/api/email/template` | Save the template (`subject`, `body`, `signature`). |
| GET | `/api/email/template/preview` | Render the template with sample substitutions. |
| GET | `/api/email/status` | Campaign status: whether a template exists, send progress, scheduler config, and the active mail provider. |
| POST | `/api/email/schedule` | Update scheduler config: enabled, send time, timezone, daily limit. |
| POST | `/api/email/send` | Send to eligible Not-Mailed contacts, capped by the remaining daily limit. 409 when sending is paused. |
| POST | `/api/email/pause` | Pause sending. |
| POST | `/api/email/resume` | Resume sending. |
| POST | `/api/email/stop` | Stop the campaign. |
| POST | `/api/email/retry` | Retry failed sends. Body optional: `mode` and `ids`. |
| POST | `/api/email/clear` | Clear send marks, making contacts eligible again. |
| GET | `/api/email/history` | Past campaigns, paginated. |
| GET | `/api/email/logs` | Per-recipient send log, paginated. |

`GET /api/email/history`: `page` (≥1), `page_size` (**default 20, max 200**). `GET /api/email/logs`: `status` (`sent` | `failed`), `page` (≥1), `page_size` (**default 50, max 500** — note the different default from every other paginated endpoint).

When `EMAIL_PROVIDER` is `dev` (no `RESEND_API_KEY` configured), the dispatcher is a mock and **no mail is actually delivered** — `GET /api/email/status` reports the provider so the UI can say so.

### dashboard — `/api/dashboard`

Read-only aggregation over the caller's own data.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/dashboard` | Full dashboard payload in one call: stats, overviews, charts, activity, notifications. |
| GET | `/api/dashboard/stats` | Statistics cards only. |
| GET | `/api/dashboard/activity` | Recent activity feed. |
| GET | `/api/dashboard/notifications` | Notifications and tips. |
| GET | `/api/dashboard/search` | Global search across the user's data. |

`GET /api/dashboard/activity` takes `limit` (default 12, 1–50). `GET /api/dashboard/search` takes `q` (defaults to empty; minimum 2 characters to return anything). The sub-resources exist so a panel can refresh alone without re-running the full aggregation.

### analytics — `/api/analytics`

Read-only. **Every route below accepts the same optional filter set**, so one filter selection updates every section consistently: `start_date`, `end_date` (ISO dates, inclusive bounds), `company`, `job_title`, `status` (an application status or status group), `min_match` (0–100), `min_ats` (0–100), `email_status`. Sections echo the applied `filters` back in the response.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/analytics` | Full analytics payload: sections, performance, trends, insights, comparison. Also takes `period`. |
| GET | `/api/analytics/ats` | ATS analytics section. |
| GET | `/api/analytics/jobs` | JD match analytics section. |
| GET | `/api/analytics/applications` | Application analytics section. |
| GET | `/api/analytics/emails` | Cold email analytics section. |
| GET | `/api/analytics/trends` | Time-bucketed trends. `period` = `daily | weekly | monthly | yearly`. |
| GET | `/api/analytics/insights` | Insights and recommendations. |
| GET | `/api/analytics/export` | Download the analytics report. `format` = `csv | xlsx | pdf` (default `pdf`); an unsupported value is 400. |

### settings — `/api/settings`

Every route is scoped to the calling user. **Three operations additionally require the password in the body**, because a hijacked session alone must not be able to take over or destroy an account: changing the email, changing the password, and deleting the account. A wrong password on any of them is 401.

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/settings` | Everything the settings page needs in one call: profile, account, security, preferences, notifications, about. |
| PUT | `/api/settings/profile` | Update name, job title, links. Only fields actually sent are touched. |
| POST | `/api/settings/profile/photo` | Upload a profile photo (max 2 MB; 413 above that). |
| GET | `/api/settings/profile/photo` | Serve the photo back, inline, with `Cache-Control: private`. |
| DELETE | `/api/settings/profile/photo` | Remove the photo. |
| PUT | `/api/settings/account` | Request an email change. **Requires `password`**; sends an OTP to the new address. |
| POST | `/api/settings/account/verify` | Confirm the OTP and switch the address. **Returns a new token** — the JWT subject is the email, so the old token stops resolving. 429 after too many wrong attempts. |
| DELETE | `/api/settings/account/pending` | Abandon a pending email change. |
| PUT | `/api/settings/password` | Change the password. **Requires `current_password`.** Revokes all sessions and returns a fresh token, so the calling device stays signed in and every other is signed out. |
| POST | `/api/settings/logout-all` | Revoke every session, **including this one**. |
| PUT | `/api/settings/preferences` | Update resume / application / campaign preferences. |
| PUT | `/api/settings/notifications` | Update notification toggles. |
| POST | `/api/settings/export` | Download every record held for this account as a JSON bundle. |
| DELETE | `/api/settings/data/{resource}` | Clear a data class: `ats-reports` \| `job-descriptions` \| `contacts`. |
| DELETE | `/api/settings/account` | Permanently delete the account, its files and every related record. **Requires `password`** in the body. |

## Conventions

REST-ish, and consistent within a module rather than across all of them. The rules that do hold everywhere:

- **User scoping is total.** No endpoint takes a user id. The subject is always the token's bearer, resolved in the dependency.
- **Ownership failures are 404, not 403.** Asking for another user's resume is indistinguishable from asking for one that does not exist, so the API never confirms that another user's record exists.
- **Collection paths carry no trailing slash** — `/api/contacts`, not `/api/contacts/`.
- **Static segments are registered before parameterised ones** where they would collide (`/contacts/import` before `/contacts/{id}`, `/applications/search` before `/applications/{id}`).
- **Paginated endpoints share a shape**: `page` (≥1, default 1) and `page_size` with a per-module clamp. There is no cursor pagination anywhere.
- **Bulk-ish list responses are enveloped** (`total`, the rows, and usually a `summary`), never a bare JSON array.

The inconsistencies below are real. They are recorded rather than fixed because the frontend already depends on them:

- **The resume router is singular; its siblings are plural.** `/api/resume` is a collection but reads as `/api/resume`, while `/api/jobs`, `/api/contacts` and `/api/applications` are plural. `/api/ats`, `/api/email`, `/api/dashboard`, `/api/analytics` and `/api/settings` are singular too, but those are feature namespaces rather than collections, so only resume is genuinely out of step.
- **PUT is used for partial updates throughout.** `PUT /api/applications/{id}`, `PUT /api/contacts/{id}` and `PUT /api/settings/profile` all `model_dump(exclude_unset=True)` — they merge the fields you send and leave the rest alone, which is PATCH semantics under a PUT verb. `PUT /api/resume/{id}` is narrower still: it only renames. PATCH is reserved for single-field state changes (`PATCH /api/resume/{id}/active`, `PATCH /api/applications/{id}/status`), so the two verbs are split by *scope of change* rather than by replace-vs-merge. No PUT on this API is a true whole-resource replacement.
- **Resume actions put the verb before the id; ATS puts it after.** `/api/resume/download/{id}` and `/api/resume/preview/{id}` versus `/api/ats/report/{id}/pdf`. Both mean "this resource, rendered that way".
- **`GET /api/applications/search` is redundant with `GET /api/applications?search=`.** It is the same service call with fewer filters and `q` instead of `search`; it exists as a shortcut for the global search box.
- **The jobs list filter is named `filter`.** It shadows a Python builtin and says nothing about what it filters on (it is a match-score band). `min_match` on the analytics routes does the same job under a self-describing name.
- **`POST /api/settings/export` is a POST for a read-only download**, while the equivalent `GET /api/analytics/export` is a GET. Neither mutates anything.
- **`DELETE /api/settings/account` requires a request body** (the password). Legal, but some HTTP clients and proxies drop bodies on DELETE.
- **`DELETE /api/settings/data/{resource}` takes a slug, not an id** — `ats-reports`, `job-descriptions`, `contacts` — so it is a path-encoded enum rather than a resource address.
- **Page-size clamps differ per module** with no single rationale: applications 200, contacts 500, jobs 100, email logs 500, email history 200. Email logs also default to 50 where everything else defaults to 20.
- **Upload limits differ per module** and are enforced in different places: resume 10 MB (configurable via `MAX_FILE_SIZE`), contact import 15 MB, JD 5 MB, profile photo 2 MB (the last three are hard-coded constants).
