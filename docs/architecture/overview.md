# Architecture Overview

How the layers fit together, and why. Read this once and the codebase should
navigate itself.

---

## 1. System shape

Three pieces:

```
React/Vite SPA  ──HTTP+JSON──>  FastAPI  ──SQLAlchemy──>  PostgreSQL (Supabase)
 (frontend/)                    (backend/app/)             + Supabase Storage (prod)
 Vercel                          Render                     local disk (dev)
```

The frontend is a single-page React 19 app built by Vite, served separately from
the API. It talks to the backend with the browser's built-in **`fetch`**, sending
a bearer token read from `localStorage` on every authenticated call:

```js
function authHeaders() {
  const token = localStorage.getItem("token")
  return token ? { Authorization: `Bearer ${token}` } : {}
}
```

That helper is repeated at the top of each file in `frontend/src/services/`.

**There is no axios.** `frontend/src/lib/axios.js` exists but is a zero-byte file
— nothing imports it, and `axios` is not in `frontend/package.json`. Do not build
on it; add to the `fetch` pattern instead. The one deviation is
`frontend/src/services/resumeService.js`, which drops to `XMLHttpRequest` for
uploads because `fetch` cannot report upload progress.

Two constants files are the seams between the app and its URLs:

| File | Owns |
| --- | --- |
| `frontend/src/constants/api.js` | Every backend endpoint, grouped per module (`RESUME_ENDPOINTS`, `ATS_ENDPOINTS`, …), derived from `API_BASE`. Also mirrors backend limits (`MAX_FILE_SIZE`, `ALLOWED_EXTENSIONS`) for client-side pre-validation. |
| `frontend/src/constants/routes.js` | Every client-side route path, as the `ROUTES` object. |

Neither a URL string nor a route path should be written inline in a component.
The API base comes from `VITE_API_URL`, defaulting to `http://127.0.0.1:8000`.

---

## 2. Backend layering

Three layers, one direction of dependency:

```
app/api/routes/   ──>   app/services/   ──>   app/repositories/   ──>   models
   (thin HTTP)          (business logic)        (data access)
```

The contract:

**Routes are thin.** A route reads the request, delegates to a service, and
translates the service's domain error into an `HTTPException`. Nearly every route
file defines the same four-line helper:

```python
def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)
```

Services are constructed through a `Depends` provider that hands them the session
— `def get_resume_service(db: Session = Depends(get_db)) -> ResumeService: return ResumeService(db)`
— so a route never builds a repository or touches the ORM itself.

**Services hold the logic.** Every service takes `db` as its first constructor
argument and builds its own repositories from it. A service is framework-agnostic:
it knows nothing about HTTP, and signals failure by raising
`ResumeServiceError(status_code, detail)`, defined in
`app/services/resume_service.py`. The name is historical — it is the *shared*
domain error raised by all nineteen service modules that raise anything, not a
resume-specific one, and `app/exceptions/__init__.py` says so explicitly. Where a
module needs a distinct error it subclasses the idea rather than reaching for
HTTP: `StorageError` (`app/services/storage.py`) and `ContactImportError`
(`app/services/contact_import_service.py`).

Services compose. `SettingsService` is the clearest example — it is a facade over
six narrower services (`profile`, `security`, `preferences`, `notifications`,
`exporter`, `deletion`), split because they change for different reasons and have
different auth requirements.

**Repositories do data access and scope by `user_id`.** They hold no business
rules — no validation, no storage, no invariant enforcement — only reads and
writes of one model's rows, and every query carries the owner's id so a caller
cannot reach another user's data by guessing an integer:

```python
def get_by_id(self, resume_id: int, user_id: int) -> Optional[Resume]:
    return (
        self.db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == user_id)
        .first()
    )
```

One repository is scoped differently, and it is worth knowing why.
`JDMatchRepository` (`app/repositories/jd_match_repository.py`) keys on
`resume_id` and `jd_id`, because `jd_matches` has no `user_id` column — the row
hangs off a resume. Ownership is still enforced, one step earlier: every caller
reaches it through a resume or JD it has already fetched with a user-scoped
query. In `JobService.get`, for instance, `self.repo.get_by_id(jd_id, user_id)`
and `self.resumes.repo.get_active(user_id)` both run first, and only their
results are passed to `self.matches.get(active.id, jd.id)`. If you add a caller,
preserve that: fetch the resume through `ResumeRepository` scoped by user, then
use its id.

### The exception: `auth.py`

**`app/api/routes/auth.py` is the only feature in the codebase with its business
logic in the route layer.** It has no service. The routes query `User` directly
through `db.query(User)`, hash passwords, generate and compare OTP codes, mint
tokens inline, and raise `HTTPException` directly — twenty times across signup,
verify-email, resend-otp, login, forgot-password and reset-password.

This is real inconsistency, not a subtlety you have missed. It predates the
layering and has not been retrofitted. Read it as it is, and do not treat it as
the pattern to copy — every other module, including the closely related
`app/api/routes/settings.py` (which handles password changes and email changes),
goes through a service and raises `ResumeServiceError`. If you extend auth,
prefer moving logic down into a service over adding a twenty-first
`raise HTTPException`.

For comparison, the `HTTPException` raises that do appear outside `auth.py` are
not business logic: they are `_handle(exc)` translations, or guards on the shape
of the request itself before any service is called — an unsupported export format
in `analytics.py`, an oversized upload in `jobs.py` and `contacts.py`, an export
that must fail cleanly rather than 500 in `settings.py`.

---

## 3. Cross-cutting concerns

| File | Responsibility |
| --- | --- |
| `app/core/config.py` | `Settings` — one object reading the environment, plus `validate()`, the production guard. |
| `app/core/logging.py` | Structured logging: `request_id_var` contextvar, `RedactionFilter`, JSON/text formatters. |
| `app/middleware/request_context.py` | `RequestContextMiddleware` — request id, timing, one access-log line. |
| `app/middleware/rate_limit.py` | In-process fixed-window limiter, used as a route dependency. |
| `app/exceptions/handlers.py` | Global handlers giving every failure one shape. |

### Configuration

`Settings` reads `backend/.env` and exposes everything as class attributes;
`settings.is_production` gates behaviour on `ENVIRONMENT`. The important part is
`settings.validate()`, called from the `lifespan` startup hook in `app/main.py`.
In production it **raises** — refusing to boot — if `SECRET_KEY` is a known
placeholder (`INSECURE_SECRET_KEYS`) or under 32 characters, if `DATABASE_URL` is
unset, if `CORS_ORIGINS` is empty or contains `*`, or if `SQL_ECHO` is on. The
reasoning is in the docstring: a production app whose tokens are signed with a
published default key looks healthy while every account on it is forgeable, which
is strictly worse than not booting. In development `validate()` returns
immediately.

### Logging

Call `get_logger(__name__)` per module. Structured fields travel in `extra=`,
never interpolated into the message, so they stay queryable:

```python
logger.info("resume uploaded", extra={"user_id": 4, "resume_id": 9})
```

`LOG_JSON` picks one JSON object per line (production) or a human-readable line
(local). Two filters are installed on the handler: `RequestIdFilter` stamps the
current `request_id_var` onto every record, and `RedactionFilter` blanks any
`extra=` field whose key looks like a credential (`password`, `token`, `otp`,
`session`, `hashed`, …). The filter is a backstop for mistakes — it can only see
keys, not a secret interpolated into the message string, so don't put one there.

### Request flow

The runtime stack, outermost first (verified against Starlette 1.3.1 — note that
`add_middleware` *inserts at the front* of `user_middleware`, so the **last**
middleware added ends up outermost):

```
ServerErrorMiddleware        (Starlette, always outermost)
  └─ CORSMiddleware          (added second in main.py → outer)
      └─ RequestContextMiddleware
          └─ ExceptionMiddleware
              └─ router → route dependencies → route → service → repository
```

A request travels it like this:

1. **`ServerErrorMiddleware`** wraps everything. Starlette pulls the
   `@app.exception_handler(Exception)` catch-all registered by
   `register_exception_handlers` out of the handler map and installs it *here*,
   not in `ExceptionMiddleware`.
2. **`CORSMiddleware`** checks the origin against the `CORS_ORIGINS` allowlist.
   Credentials are allowed, so the list must be explicit — a wildcard is a
   combination browsers reject outright, and `validate()` refuses to start with
   one.
3. **`RequestContextMiddleware`** takes `X-Request-ID` from the caller or mints a
   12-hex-char id, publishes it, starts a `perf_counter`, and on the way out sets
   `X-Request-ID` and `X-Response-Time-ms` on the response and emits one access
   log line — at `WARNING` if the request took ≥ 1000 ms, so slow requests stand
   out in a busy log. Health-check paths in `_QUIET_PATHS` are not logged.
4. **`ExceptionMiddleware`** dispatches the remaining registered handlers
   (`ResumeServiceError`, `StorageError`, `RequestValidationError`,
   `StarletteHTTPException`).
5. **Route dependencies** run: any `RateLimiter`, then `get_current_user` (decode
   JWT → load user → revocation check → active check), then `get_db`.
6. **The route** delegates to a service, which uses repositories.

#### Why the request id lives in two places

`RequestContextMiddleware` publishes the id **twice** — on the `request_id_var`
contextvar *and* on `request.state.request_id`. This is deliberate, and the
duplication is the point.

The contextvar is the convenient one: a service several layers down that has no
`Request` to hand still gets its log records correlated automatically. But the
contextvar is reset when the middleware unwinds, and `ServerErrorMiddleware` —
which runs the catch-all 500 handler — sits **outside** `RequestContextMiddleware`
in the stack above. By the time that handler runs, the contextvar is already
empty. Without the scope copy, the one error response that most needs correlating
would be the only one without a correlation id.

Hence `_request_id()` in `app/exceptions/handlers.py` prefers the scope and falls
back to the contextvar:

```python
return getattr(request.state, "request_id", "") or request_id_var.get()
```

If you add middleware, keep `RequestContextMiddleware` inside anything that
handles errors, and don't remove either publication.

> **Note:** the comment above `add_middleware(RequestContextMiddleware)` in
> `app/main.py` claims it wraps CORS and therefore times requests CORS rejects.
> The runtime stack shows the opposite — CORS is outer, and it answers preflight
> `OPTIONS` without calling inward, so preflights are never timed or logged. The
> comment is stale; the code is fine.

### Error shape

Every failure leaves the API as `{"detail": "...", "request_id": "..."}`,
whichever layer raised it, so the frontend parses one thing. The handlers split
by fault: a `ResumeServiceError` under 500 is an expected user-facing outcome and
logs at `INFO` with no traceback; 5xx is the service admitting fault and gets the
stack. The catch-all logs everything and returns nothing — a traceback may name
internal paths, SQL or user data, so the client gets only a request id to quote.
`RequestValidationError` is flattened from FastAPI's nested list into
`"field: message"`, with the raw errors kept under `errors`.

### Rate limiting

`RateLimiter` is a route dependency, so each endpoint sets its own budget:

```python
_OTP_SUBMIT_LIMIT = rate_limit(times=10, seconds=300)
```

Read the module docstring before relying on it. State is **in-process**: with
multiple workers or replicas each holds its own counters, so the effective limit
is roughly `limit x workers`. Counting is a fixed window, not sliding, so a
caller can spend a full budget at the end of one window and again at the start of
the next. Both are accepted trade-offs — the alternative today is no limit at
all, and a loosened bound still turns unbounded OTP brute force into a bounded,
noisy attack. A shared Redis backend is the correct fix once this runs on more
than one instance; the call sites would not change. Toggle with
`RATE_LIMIT_ENABLED`.

---

## 4. Storage abstraction

`app/services/storage.py` keeps the filesystem out of the rest of the app.
Nothing outside this module opens a file.

- **`StorageBackend`** (ABC) — the interface: `build_key`, `save`, `read`,
  `delete`, `exists`.
- **`LocalStorageBackend`** — development. Writes under `settings.UPLOAD_DIR`
  (`backend/uploads`), in `settings.RESUME_SUBDIR`.
- **`SupabaseStorageBackend`** — production (Stage 17). Implements the same five
  methods against a private Supabase Storage bucket, authenticated with the
  service-role key (server-side only). `get_storage()` builds it when
  `STORAGE_BACKEND=supabase`. The `supabase` client is imported lazily inside the
  backend, so local development and the test suite (which run
  `STORAGE_BACKEND=local`) never need the package installed. Flipping the setting
  is the whole swap: no service, repository or route changes.

`get_storage()` returns a lazily-built process-wide singleton chosen by
`settings.STORAGE_BACKEND`.

### `Resume.file_path` holds a storage key, not a path

The value persisted in `Resume.file_path` is a **backend-relative storage key**
with a server-generated UUID filename — `resumes/12/ab12cd34….pdf` — never an
absolute path, and never anything derived from the name the user uploaded:

```python
def build_key(self, user_id: int, extension: str) -> str:
    ext = extension.lower().lstrip(".")
    return f"{self.subdir}/{user_id}/{uuid.uuid4().hex}.{ext}"
```

Two reasons, both load-bearing:

**Portability.** The same key means something to every backend. A local
deployment resolves it under `UPLOAD_DIR`; a Supabase deployment resolves it
inside a bucket. Had rows stored `/Users/…/backend/uploads/…`, the database would
be pinned to one machine's directory layout and migrating to object storage would
mean rewriting every row.

**Traversal safety.** The key is server-generated and opaque, so a crafted
filename never becomes a path. `LocalStorageBackend._abs_path` then re-checks it
as defence in depth, resolving the candidate and confirming it stays under the
base directory:

```python
candidate = (self.base_dir / key).resolve()
base = self.base_dir.resolve()
if base not in candidate.parents and candidate != base:
    raise StorageError("Resolved storage path escapes the upload directory.")
```

The user's original filename is preserved separately in `Resume.file_name` and
the display name in `Resume.resume_name` — that is what the download route
rebuilds a friendly `Content-Disposition` from. Keep the split: names are
presentation, keys are identity.

---

## 5. Frontend structure

```
frontend/src/
  pages/           route-level screens, one per route (Dashboard.jsx, Resume.jsx, …)
  components/
    <feature>/     dashboard/, analytics/, resume/, ats/, jd/, application/,
                   contact/, email/, settings/, common/
    ui/            primitives — Button, Card, Dialog, Table, Tabs, Toast, …
                   (Radix-based, project-styled)
  context/         AuthContext.jsx, ThemeContext.jsx
  services/        one API client per module — the only place fetch() is called
  hooks/           useResume, useATS, useJob, useApplications, useContacts, …
  layouts/         DashboardLayout, AuthLayout, MainLayout, BlankLayout
  constants/       api.js, routes.js, roles.js
  lib/ utils/      helpers, validators, formatters
```

**`AuthContext`** (`context/AuthContext.jsx`) is the session's single source of
truth. It holds `user`, `token`, `isAuthenticated` and `loading`; on mount it
reads `localStorage.token` and validates it against `GET /api/auth/me`, clearing
the session if that fails. `loginUser(token, user)` and `logoutUser()` are the
only sanctioned ways to write the token. `components/ProtectedRoute.jsx` consumes
it to gate routes.

**Services own the network.** Components call
`services/<module>Service.js`, never `fetch` directly — the header on
`resumeService.js` says so outright: *"Components must call this service — never
fetch() directly."* Each service attaches the bearer header, unwraps the
`{detail}` error body into an `Error`, and imports its URLs from `constants/api.js`.

### Charts are hand-rolled — do not add a chart library

There is **no** charting dependency: no recharts, no chart.js, no d3, no victory.
Check `frontend/package.json` before reaching for one. Every chart is
dependency-free inline SVG living in two directories:

| Component | File |
| --- | --- |
| `BarChart` | `components/dashboard/charts/BarChart.jsx` |
| `DonutChart` | `components/dashboard/charts/DonutChart.jsx` |
| `Sparkline` | `components/dashboard/charts/Sparkline.jsx` |
| `HorizontalBarChart` | `components/analytics/charts/HorizontalBarChart.jsx` |
| `TrendLineChart` | `components/analytics/charts/TrendLineChart.jsx` |

They are small, take plain data (`[{label, value, color}]`), theme themselves
through CSS custom properties (`var(--color-border)`, `var(--color-foreground)`),
and handle their own empty states. **Reuse or extend these** rather than adding
recharts — a chart library would dwarf them in bundle size, would not inherit the
theme tokens for free, and would fragment the visual language across two
directories that currently agree.

### Code splitting

`App.jsx` lazy-loads **every** page through `React.lazy(() => import(...))`,
wrapped in a single `<Suspense fallback={<Loader fullPage />}>` around the whole
`<Routes>` tree. Only the shell — `AuthProvider`, `ThemeWrapper`,
`DashboardLayout`, `ProtectedRoute`, `Toaster`, `Loader` — is in the entry chunk;
the build output in `frontend/dist/assets/` shows the resulting per-page chunks.
Add new pages the same way: `const Foo = lazy(() => import("./pages/Foo"))`, not
a static import.

---

## 6. Module map

Every router is mounted in `app/main.py` under `/api/<module>`. Repositories are
in `app/repositories/`, services in `app/services/`.

| Module | Route file | Main service(s) | Repository / repositories |
| --- | --- | --- | --- |
| **Auth** | `routes/auth.py` | *none — logic is in the route (see §2)*; `services/email.py` for OTP delivery | *none — queries `User` directly* |
| **Resume** | `routes/resume.py` | `resume_service.py` (`ResumeService`) | `resume_repository.py`, `settings_repository.py` |
| **ATS** | `routes/ats.py` | `ats_service.py` (analysis), `ats_report_service.py` (scoring + reports), supported by `ats_parser_service.py`, `ats_score_service.py`, `ats_validation_service.py` | `ats_repository.py`, `ats_score_report_repository.py` |
| **JD matching / analysis** | `routes/jobs.py` | `job_service.py`, `resume_matcher_service.py`, `jd_analysis_service.py`, supported by `jd_parser_service.py`, `matching_engine.py`, `keyword_comparison_service.py`, `score_calculator.py`, `recommendation_service.py`, `preparation_service.py` | `job_repository.py`, `jd_match_repository.py` |
| **Applications** | `routes/applications.py` | `application_service.py`, supported by `application_filter_service.py`, `application_search_service.py`, `status_update_service.py` | `application_repository.py`, `job_repository.py`, `jd_match_repository.py`, `settings_repository.py` |
| **Contacts** | `routes/contacts.py` | `contact_service.py`, `contact_import_service.py`, `contact_export_service.py`, `contact_validation_service.py`, `duplicate_detection_service.py` | `contact_repository.py` |
| **Email campaigns** | `routes/email.py` | `campaign_service.py`, `email_template_service.py`, `scheduler_service.py`, `email_dispatch_service.py`, `email_logging_service.py`, `email_queue_service.py`, `retry_service.py`; provider in `services/providers/email_provider.py` | `campaign_repository.py` (`CampaignConfigRepository`, `CampaignRepository`, `EmailLogRepository`), `contact_repository.py`, `email_template_repository.py` |
| **Dashboard** | `routes/dashboard.py` | `dashboard_service.py`, supported by `statistics_service.py`, `recent_activity_service.py`, `notification_service.py` | `resume_repository.py`, `ats_score_report_repository.py`, `campaign_repository.py` |
| **Analytics** | `routes/analytics.py` | `analytics/analytics_service.py` (facade), with `stats_service.py`, `trend_service.py`, `insight_service.py`, `export_service.py`, `filters.py` | `resume_repository.py`, `ats_score_report_repository.py`, `campaign_repository.py` |
| **Settings** | `routes/settings.py` | `settings/settings_service.py` (facade over `profile_service.py`, `security_service.py`, `preference_service.py`, `notification_service.py`, `data_export_service.py`, `account_deletion_service.py`) | `settings_repository.py` |
| **Health** | `routes/health.py` | *none — checks database, storage and email inline* | *none* |

Two structural notes. **Analytics is read-only**: it owns no tables and performs
no business logic, only aggregates over rows the other modules already own — its
package docstring is explicit about this. **Settings owns almost no storage**:
each setting lives wherever the module that reads it keeps its state (profile on
`users` columns, campaign config on `EmailCampaignConfig`, active resume on
`Resume.is_active`), and the package is simply the one place that knows how to
reach them all.

---

## 7. Conventions worth knowing

**The JWT subject is the email address.** `create_access_token(subject=user.email)`
puts the address in `sub`, and `get_current_user` looks the user up by it. The
consequence: **an email change invalidates the caller's own token**, because the
old `sub` no longer resolves to anybody. Any flow that changes an address must
mint a replacement — `POST /api/settings/account/verify` does exactly that and
returns a fresh `TokenResponse`. If you add another path that mutates
`User.email`, it must do the same or it will silently sign the user out.

**Session revocation compares milliseconds, not seconds.** "Log out everywhere"
stamps `User.sessions_valid_from`; `_is_revoked` in `app/api/dependencies.py`
rejects any token issued before that instant. The comparison uses the custom
**`iat_ms`** claim, because the standard `iat` is only accurate to the second —
too coarse here. A revocation and a login in the same second would be
indistinguishable, so a second-precision check either leaks a ~1s window where
revocation doesn't apply, or invalidates the replacement token the flow just
issued. Tokens carrying neither claim predate Stage 15 and are honoured until
they expire, rather than logging everybody out on deploy; tokens carrying only
`iat` fall back to seconds. This is why `POST /api/settings/password` returns a
new token: it revokes every session, then hands the caller a fresh one so the
device they are actually using stays signed in.

**Services never raise `HTTPException`.** They raise
`ResumeServiceError(status_code, detail)` and let the route (or the global
handler) turn it into a response. A service that imports `fastapi` has taken a
wrong turn — it becomes untestable without a request and unusable from the
scheduler or a script. The lone exception is `app/api/routes/auth.py`, which has
no service at all (§2).

**Schema belongs to Alembic.** `alembic upgrade head` is the only schema
authority. `init_db()`/`create_all` runs at startup in development and tests only,
and `app/main.py` skips it in production deliberately: against an existing
database `create_all` silently skips tables that exist, so it never applies a
column or index added by a later migration — it looks like schema management
while doing nothing.

**`ResumeServiceError` is the shared domain error**, despite the name. Import it
from wherever you already are; new code may prefer the neutral re-export point in
`app/exceptions/`.

**Frontend constants mirror backend limits on purpose.** `MAX_FILE_SIZE`,
`ALLOWED_EXTENSIONS`, `APPLICATION_STATUSES`, `ANALYTICS_PERIODS` and friends are
duplicated in `constants/api.js` for client-side pre-validation. The backend
remains the enforcer — the mirror is a UX affordance, never a substitute. Change
one, change both.
