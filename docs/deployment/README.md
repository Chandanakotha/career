# Deployment & Backup/Recovery

**Status: this application has never been deployed to a live environment.** Stage
17 prepared it to be. The repository is now deploy-ready — the two code blockers
below are resolved and the platform configs are committed — but no step here has
yet been executed against a real production account. Treat every command as a
proposal that you are the first person to test end to end, and expect to correct
this file as you go.

The target platforms are **Vercel** (frontend), **Render** (backend), **Supabase**
(Postgres + Storage), and **Resend** (email). Two committed files drive the two
services:

* [`render.yaml`](../../render.yaml) — the Render Blueprint for the backend:
  build, `alembic upgrade head` as a pre-deploy step, the uvicorn start command,
  `healthCheckPath: /health/ready`, and every environment variable (safe defaults
  inline, secrets as `sync: false` prompts, `SECRET_KEY` via `generateValue`).
* [`frontend/vercel.json`](../../frontend/vercel.json) — Vite framework preset,
  SPA rewrite to `index.html`, long-cache headers for hashed assets, and baseline
  security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
  `Permissions-Policy`, HSTS).

CI (`.github/workflows/ci.yml`) runs the backend suites, the frontend
lint/test/build, and — the part that matters most here — `alembic upgrade head`
against a real Postgres service, since the test suites use `create_all` and never
exercise the migrations themselves.

**Two former blockers are now resolved** (see
[known-limitations.md](../known-limitations.md#stage-17-blockers)):

* **Supabase storage is implemented.** `app/services/storage.py` now ships
  `SupabaseStorageBackend`; `STORAGE_BACKEND=supabase` uses a private bucket
  instead of raising. `supabase` is in `requirements.txt`, imported lazily. See
  [Files](#files-uploads).
* **CI exists.** `.github/workflows/ci.yml` runs tests and migrations on push.

**One blocker remains, and it is operational, not code:** email must be
configured or authentication is dead. Set `RESEND_API_KEY` and a verified
`MAIL_FROM`, and confirm `/health` reports the `resend` provider — details in §1.

---

## 1. Pre-deploy checklist

Most of this list is enforced by `Settings.validate()` in
`backend/app/core/config.py`, which the FastAPI lifespan in `app/main.py` calls
before the application serves anything. It is important to understand what that
function does: **it raises, it does not warn.** If the configuration is unsafe,
the process dies at startup with a `RuntimeError` listing every problem it found.

That is deliberate, and it is the behaviour you want. An app that boots with a
placeholder signing key looks completely healthy — probes pass, pages load,
logins succeed — while every JWT it issues is forgeable by anyone who has read
the source. A failed boot is loud, obvious, and fixable in a minute. A
successful boot on a published key is a silent total compromise of every account.
If startup fails, read the error and fix the config; never reach for a way to
skip the check.

`validate()` returns immediately when `ENVIRONMENT` is not `production`, so
none of these checks protect you if you forget the first line of the checklist.

| # | Check | Enforced by `validate()`? |
| --- | --- | --- |
| 1 | `ENVIRONMENT=production` — exactly this string, lowercased and stripped | No. This is the switch that turns everything else on. |
| 2 | `SECRET_KEY` is freshly generated, ≥ 32 chars, and not a placeholder | Yes — rejects `""`, `change_this_later`, `changeme`, `secret`, `your-secret-key-here`, and anything under 32 characters |
| 3 | `DATABASE_URL` is set and points at the production Postgres/Supabase database | Yes — rejects empty |
| 4 | `CORS_ORIGINS` names the real deployed frontend origin, exactly | Yes — rejects empty and rejects `*` |
| 5 | `SQL_ECHO=false` | Yes — rejects `true` |
| 6 | `LOG_JSON=true` | No — recommended, not enforced |
| 7 | `RESEND_API_KEY` and `MAIL_FROM` set | **No — and this one is silent. See below.** |
| 8 | `STORAGE_BACKEND=supabase` (with `SUPABASE_URL` + `SUPABASE_SERVICE_ROLE_KEY`) so uploads survive redeploys | No — but `local` in production silently loses files |

Generate the secret key with the exact command the error message itself
recommends, and store the output in your secret manager before you paste it
anywhere:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

On `CORS_ORIGINS`: the app sets `allow_credentials=True`, and browsers refuse to
combine credentialed requests with a wildcard origin. A wildcard here would not
merely be insecure, it would not work — so `validate()` rejects `*` outright.
List the frontend origin exactly, scheme and all (`https://app.example.com`), with
no trailing slash. A mismatched origin produces cross-origin failures in the
browser that look nothing like a CORS problem from the server side, because the
server never sees a rejected request as an error.

**On email — the checklist item that fails quietly.** `EMAIL_PROVIDER` is
derived in `config.py`: it is `resend` when `RESEND_API_KEY` is set to something
real, and `dev` otherwise. The `dev` provider is a **mock that accepts every
send and delivers nothing**. `validate()` does not check it, so production will
boot happily with email silently disabled — and because OTP delivery runs
through the same path, that means **nobody can verify an account, log in via
OTP, or reset a password**, while the API returns success on every one of those
calls. Worse, `/health` reports the dev provider as `"status": "up"` with a note,
not as degraded. Set `RESEND_API_KEY` and `MAIL_FROM`, then confirm
`EMAIL_PROVIDER` reads `resend` in the `/health` output before you let a real
user near the deployment.

---

## 2. Environment variables

From `backend/.env.example` and `backend/app/core/config.py`. "Required in prod"
means the app either refuses to start without it or is functionally broken
without it.

| Variable | Required in prod | Default | Notes |
| --- | --- | --- | --- |
| `ENVIRONMENT` | **Yes** | `development` | `development` \| `production`. Lowercased/stripped. Gates `validate()`, `create_all`, and console OTP output. |
| `DATABASE_URL` | **Yes** | `""` | SQLAlchemy URL, e.g. `postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres`. Tests use in-memory SQLite. |
| `SECRET_KEY` | **Yes** | `change_this_later` | JWT signing key. ≥ 32 chars, never a placeholder. Rotating it logs everyone out. |
| `ALGORITHM` | No | `HS256` | JWT algorithm. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `30` | Access-token lifetime. |
| `CORS_ORIGINS` | **Yes** | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowlist. `*` rejected in production. |
| `SQL_ECHO` | **Yes (`false`)** | `false` | Logs every statement including full JSON report blobs. Rejected in production. |
| `LOG_LEVEL` | No | `INFO` | `DEBUG` \| `INFO` \| `WARNING` \| `ERROR`. |
| `LOG_JSON` | Recommended | `false` | One JSON object per line. Set `true` in production. |
| `RESEND_API_KEY` | **Yes, in practice** | `""` | Absent ⇒ `EMAIL_PROVIDER=dev` ⇒ mock sender, no mail, no error. |
| `MAIL_FROM` | **Yes, in practice** | `onboarding@resend.dev` | The Resend sandbox default is not a deliverable production sender. |
| `EMAIL_PROVIDER` | No | derived | `resend` when the key is set, else `dev`. Override only deliberately. |
| `SUPABASE_URL` | If using Supabase storage | `""` | |
| `SUPABASE_ANON_KEY` | No | `""` | |
| `SUPABASE_SERVICE_ROLE_KEY` | If using Supabase storage | `""` | Full-privilege key. Secret manager only — never ships to the frontend. |
| `SUPABASE_STORAGE_BUCKET` | If using Supabase storage | `resumes` | |
| `STORAGE_BACKEND` | **Yes** | `local` | `local` \| `supabase`. See the blocker in [Files](#files-uploads) — `supabase` currently raises. |
| `UPLOAD_DIR` | If `local` | `backend/uploads` | Ephemeral in a container. Data loss on redeploy. |
| `RESUME_SUBDIR` | No | `resumes` | Sub-path under `UPLOAD_DIR`. |
| `MAX_FILE_SIZE` | No | `10485760` (10 MB) | Max upload size in bytes. |
| `DB_POOL_SIZE` | No | `5` | Per-process pool. See [Running the backend](#4-running-the-backend). |
| `DB_MAX_OVERFLOW` | No | `10` | Per-process burst capacity above the pool. |
| `DB_POOL_RECYCLE` | No | `1800` | Seconds. Keep below the provider's idle timeout. |
| `RATE_LIMIT_ENABLED` | No | `true` | Leave on. Limits are per-process — see the worker warning below. |

`.env` is gitignored (both `backend/.env` and `frontend/.env`) and must stay that
way. In production, prefer real environment variables injected by the platform
over a file on disk; `config.py` reads `os.getenv`, and `load_dotenv` only fills
gaps from a `.env` if one is present.

### A note on variable names

Some checklists and specs use idealised names (`JWT_SECRET_KEY`, `APP_ENV`, …).
The application only reads the names in the table above; a differently-named
variable is silently ignored. Use these canonical names:

| Sometimes called | The name the code reads |
| --- | --- |
| `APP_ENV` | `ENVIRONMENT` |
| `JWT_SECRET_KEY` | `SECRET_KEY` |
| `JWT_ALGORITHM` | `ALGORITHM` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `ACCESS_TOKEN_EXPIRE_MINUTES` |
| `RESEND_FROM_EMAIL` | `MAIL_FROM` |
| `UPLOAD_PROVIDER` | `STORAGE_BACKEND` |

---

## 3. Database migration

Alembic owns the production schema. The config lives at `backend/alembic.ini`
with the migration scripts under `backend/app/database/migrations/`. The
`sqlalchemy.url` in `alembic.ini` is the inert placeholder
(`driver://user:pass@localhost/dbname`) — `env.py` overwrites it at runtime from
`settings.DATABASE_URL`, so migrations always target whatever `.env` /
environment the process sees. Confirm you are pointed at the right database
before running anything.

From `backend/`:

```bash
alembic current          # what the database thinks it is
alembic heads            # what the code expects: a2b3c4d5e6f7
alembic upgrade head
```

The revision chain is linear, eleven revisions from `a114b1c3fb2d`
(initial) to `a2b3c4d5e6f7` (`add_settings_and_user_preferences`).

### The `create_all` trap — read this before your first deploy

The lifespan in `app/main.py` skips `init_db()` (and therefore
`Base.metadata.create_all`) when `ENVIRONMENT=production`, logging
`skipping create_all; production schema is owned by Alembic`. In development it
still runs, and **that is exactly what created the development database.**

This matters because of what `create_all` does *not* do: it creates tables and
never writes to `alembic_version`. A database built that way has the full schema
but is **unstamped** — Alembic looks at it and concludes no migration has ever
run. So `alembic upgrade head` will start from the beginning and try to
`CREATE TABLE users` on a database that already has a `users` table, and fail.

The failure is loud and harmless, but the fix depends entirely on a question you
must answer honestly:

* **A genuinely new, empty production database.** Nothing to do.
  `alembic upgrade head` builds the schema from scratch. This is the clean path,
  and it is the one to aim for.
* **A database created by `create_all`** (which is what happened locally, and
  what will happen to any Supabase database you ever pointed a development run
  at). It must be stamped before it can be migrated:

  ```bash
  alembic stamp head
  ```

  `stamp` writes `alembic_version` without running any DDL — it asserts *"this
  schema already matches HEAD."* **Only run it if that assertion is true.** If
  the schema is actually behind HEAD, stamping tells Alembic to skip the
  migrations that would have fixed it, and you get a database that is silently
  missing columns while claiming to be current — a far worse and far more
  confusing failure than the one you were trying to avoid. Verify first: compare
  the live schema against the models, or dump it and diff it. When in doubt,
  build a new database and migrate it properly rather than stamping a suspect one.

### Migrations are untested

**No test in `backend/tests/` runs Alembic.** The suite builds its schema with
`create_all` against in-memory SQLite, so it exercises the *models* and never the
*migrations*. And with `.github/workflows/` empty, there is no CI running even
that. A broken migration therefore passes everything and fails for the first
time here, against your real data.

Mitigate it by hand, every time:

1. Restore the latest dump into a scratch database (see [Backup & recovery](#8-backup--recovery)).
2. Run `alembic upgrade head` against the scratch database.
3. Only then run it against production.

Take a fresh backup immediately before migrating production, regardless.

---

## 4. Running the backend

`uvicorn` (0.49.0, in `requirements.txt`) behind a reverse proxy that terminates
TLS and forwards `X-Forwarded-For`. No `gunicorn` is currently a dependency; if
you want a process manager, add it deliberately.

```bash
cd backend
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4 --proxy-headers
```

`--proxy-headers` matters: the rate limiter derives its client key from
`X-Forwarded-For` and falls back to the socket peer, which behind a proxy is the
proxy itself — every caller would land in one bucket.

### Workers multiply the rate limit

`app/middleware/rate_limit.py` keeps its counters **in this process's memory**.
There is no shared store. Running N workers means N independent sets of counters,
and requests land on whichever worker the OS hands them to, so **the effective
budget is roughly N × the intended limit**. With `--workers 4`, the documented
"5 signups per hour" is really about 20.

This is a known, accepted weakening and it is written up in
[`docs/security.md`](../security.md) alongside the per-endpoint budgets. The
reasoning is that a 4×-loosened bound still converts unbounded OTP brute force
into a bounded, slow, noisy attack — but you should size the limits with the
worker count in mind rather than pretend the numbers in that table are what you
get. A shared Redis backend is the correct fix before this runs on more than one
instance; the call sites would not change. The counting is also fixed-window, not
sliding, so a caller can spend a full budget at the end of one window and again
at the start of the next.

### Connection pool

`app/database/session.py` configures the engine for any non-SQLite URL:

| Setting | Source | Why |
| --- | --- | --- |
| `pool_pre_ping=True` | hardcoded on | Supabase drops idle connections and a plain `QueuePool` will hand out a dead one — surfacing as *"server closed the connection unexpectedly"* on the first request after a quiet period. Costs one round-trip per checkout and removes the entire failure class. |
| `pool_size` | `DB_POOL_SIZE` (5) | Steady-state connections per process. |
| `max_overflow` | `DB_MAX_OVERFLOW` (10) | Burst capacity above the pool. |
| `pool_recycle` | `DB_POOL_RECYCLE` (1800s) | Retire connections before the provider's idle timeout does it for you. Keep it below that timeout. |

**The pool is per process, so worker count multiplies it too:**

```
total connections ≈ workers × (DB_POOL_SIZE + DB_MAX_OVERFLOW)
```

At the defaults, 4 workers is `4 × (5 + 10) = 60` connections at full burst. That
must stay under your provider's ceiling — Supabase's direct-connection limits are
small on lower plans, and exhausting them fails *every* instance at once, not
just the one that opened the last connection. Check the real ceiling in the
dashboard, divide by your worker count, and set `DB_POOL_SIZE` /
`DB_MAX_OVERFLOW` from that number rather than leaving the defaults and hoping.
If you use Supabase's connection pooler (pgBouncer) instead of a direct
connection, the arithmetic changes — verify the mode before sizing.

---

## 5. Building the frontend

```bash
cd frontend
npm ci
npm run build        # vite build → frontend/dist/
```

`dist/` is static files: serve it from a CDN or static host, or from the reverse
proxy. It needs no Node runtime.

`VITE_API_URL` is read at **build time**, not run time — Vite inlines it into the
bundle. Setting it after the fact does nothing; a wrong value means rebuilding.
Both `src/constants/api.js` and `src/services/authService.js` fall back to
`http://127.0.0.1:8000` when it is unset, so a production build with a missing
`VITE_API_URL` will silently ship a bundle that calls the user's own machine.
Set it explicitly:

```bash
VITE_API_URL=https://api.example.com npm run build
```

The two origins must agree in both directions: `VITE_API_URL` points at the
deployed API, and the origin the frontend is *served from* must appear in the
backend's `CORS_ORIGINS`. Getting one of the two right is the common failure.

Code splitting is already in place — `src/App.jsx` loads every page through
`React.lazy(() => import(...))` behind a `Suspense` boundary, and the last build
produced 116 chunks in `dist/assets/`. Routes are fetched on navigation rather
than in the initial bundle; no extra configuration is needed.

---

## 6. Health probes

Three endpoints from `app/api/routes/health.py`, registered without a prefix so
probes hit them directly. They are **unauthenticated by design** — a probe has no
credentials — and they report *status only*. Exception messages can carry a host
or a connection string, so failures return the exception *type* (`OperationalError`)
and the message goes to the log, never to an anonymous caller.

| Endpoint | Purpose | Codes |
| --- | --- | --- |
| `/health/live` | Liveness. Touches no dependency, so a database blip cannot get the container pointlessly killed and restarted. | Always 200 |
| `/health/ready` | Readiness. Runs `SELECT 1`. Returns **503 when the database is unreachable**, so the load balancer pulls the instance out of rotation instead of routing traffic into errors. | 200 / 503 |
| `/health` | Full dependency report for humans and dashboards: database (with latency), storage (probes real writability, not just existence), email (config only — it will not send a probe email). Reports `environment` and `uptime_seconds`. | 200 / 503 |

`/health` is 503 when a hard dependency is `down`, and `degraded` (still 200) when
email is unconfigured — the app serves every non-mail feature fine, and taking the
whole site out of rotation over a missing API key would be its own outage. Note
the caveat from §1: the `dev` mock provider reports `up`, not `degraded`, so
`/health` will not catch the silent-email case for you.

All three are excluded from the access log (`_QUIET_PATHS` in
`app/middleware/request_context.py`) so that per-second polling does not drown
out real traffic.

Kubernetes-style config:

```yaml
livenessProbe:
  httpGet:
    path: /health/live
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 15
  timeoutSeconds: 3
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 10
  timeoutSeconds: 3
  failureThreshold: 2
```

Keep liveness pointed at `/health/live` and never at `/health/ready` or `/health`.
Pointing liveness at a dependency check means a database hiccup restarts every
container at once — turning a brief upstream blip into a self-inflicted outage
during which the app cannot even serve the page that would tell you what broke.

---

## 7. Logging & monitoring

`app/core/logging.py` is configured once at import in `app/main.py`. With
`LOG_JSON=true` it emits one JSON object per line to stdout:

```json
{"ts":"2026-07-16T10:32:01+0000","level":"INFO","logger":"app.request","message":"request","request_id":"9f2c1a4b7e03","method":"GET","path":"/api/dashboard","status":200,"duration_ms":42.13}
```

Always present: `ts`, `level`, `logger`, `message`, plus `request_id` when inside
a request. Everything else comes from the caller's `extra=` dict, so structured
fields stay queryable instead of dissolving into prose. `exception` carries the
formatted traceback when there is one. Ship stdout to your aggregator; the app
does not write log files.

Correlation is automatic. `RequestContextMiddleware` assigns each request an id
(honouring an inbound `X-Request-ID` from a load balancer, otherwise a 12-char
uuid) and publishes it on a contextvar, so a record written by a service several
layers down carries it without knowing anything about HTTP. Every response
returns `X-Request-ID` and `X-Response-Time-ms`, both exposed via CORS — so a
user can quote an id from a bug report and you can grep for it, and "the
dashboard feels slow" is diagnosable from the browser's network tab without
reproducing it locally.

**Requests taking ≥ 1000 ms log at WARNING** instead of INFO (`slow_request_ms`
in `RequestContextMiddleware`), which makes them findable in a busy log. A
`RedactionFilter` blanks `extra=` fields whose names look sensitive (password,
token, secret, otp, session, …) — treat it as a backstop for mistakes, not a
licence to pass secrets: it cannot see a secret interpolated into the message
string.

### Gaps

Be clear-eyed about what does not exist yet:

* **No metrics endpoint.** `/metrics` is listed in `_QUIET_PATHS` but nothing
  serves it. There is no Prometheus instrumentation.
* **No error-monitoring integration.** No Sentry, no alerting. Today an
  unhandled exception produces a log line and nothing else — if nobody is reading
  the aggregator, nobody finds out.
* **No uptime monitoring.** Point an external checker at `/health/ready` at
  minimum; a health endpoint nothing polls is decoration.

The natural hook point is `_unhandled` in `app/exceptions/handlers.py` — the
catch-all `Exception` handler every unexpected failure already funnels through.
A `sentry_sdk.capture_exception(exc)` there, beside the existing
`logger.exception`, covers the whole API surface in one place. The FastAPI
integration would also work and is less code; the manual hook is worth knowing
about because it is where the request id is already in scope.

---

## 8. Backup & recovery

Nothing here has been rehearsed. That is precisely the problem this section
exists to fix, and the first rule below is the one that matters most.

### Database

Supabase takes automated backups. **The retention period depends on your plan and
must be verified in the dashboard** — do not trust a number from a document,
including this one. Go and look, write down what you find, and confirm that the
window is long enough to notice a problem before the evidence of it expires. On
lower plans the window is short enough that a quiet corruption can age out before
anyone spots it, which is the main argument for keeping your own dumps too.

Manual dump (custom format — compressed, and restorable selectively):

```bash
pg_dump "$DATABASE_URL" -Fc -f career-$(date +%F).dump
```

Restore:

```bash
pg_restore --clean --if-exists -d "$DATABASE_URL" career-YYYY-MM-DD.dump
```

`--clean --if-exists` drops existing objects before recreating them. Read that
sentence twice before pointing it at a database you care about — the command that
repairs a broken database is the same command that destroys a working one, and
the only difference is the value of `$DATABASE_URL` at the moment you press
enter. Echo the target first.

Recommendations:

* Run the dump on a schedule (a nightly cron or platform scheduled job), not
  by hand. A backup that depends on someone remembering is not a backup.
* **Store dumps off-provider** — a different cloud, or object storage under a
  different account. Backups that live inside the account they protect share a
  fate with it: a billing lapse, a compromised credential, or an errant delete
  takes both.
* Keep dumps encrypted at rest. They contain every user's data.

**A backup is not a backup until you have rehearsed a restore.** Untested dumps
fail for dull, entirely predictable reasons — a truncated upload, a version skew
between `pg_dump` and the server, a missing extension, a password nobody wrote
down — and you discover every one of them at the exact moment you can least
afford to. Restore into a scratch database on a schedule, confirm the row counts
and that the app boots against it, and *then* call it a backup. The scratch
database you use for this is also the one to test `alembic upgrade head` against
(§3), so the two disciplines pay for each other.

### Files (uploads)

**Read this before deploying.** `STORAGE_BACKEND=local` writes resumes to
`UPLOAD_DIR` on the container's local disk. Container filesystems are ephemeral:
**every redeploy, restart, crash, or rescale silently destroys every uploaded
file**, and the database keeps its `Resume` rows pointing at storage keys that no
longer resolve. There is no error at deploy time — the data is simply gone, and
you find out when a user opens a resume. **Local storage must not be used in
production.**

The intended answer is the Supabase bucket, and it is now implemented:

* `app/services/storage.py` defines the `StorageBackend` ABC, a working
  `LocalStorageBackend`, and `SupabaseStorageBackend`.
* `get_storage()` builds `SupabaseStorageBackend` when `STORAGE_BACKEND=supabase`.
  Its constructor raises a clear `StorageError` if `SUPABASE_URL` /
  `SUPABASE_SERVICE_ROLE_KEY` are missing, or if the `supabase` package is not
  installed — rather than failing cryptically on first upload.
* `supabase` is in `requirements.txt`, imported lazily inside the backend so
  local development and the test suite (which run `STORAGE_BACKEND=local`) don't
  need it installed.

**Before the first deploy you must create the bucket.** In the Supabase
dashboard, create a **private** Storage bucket named to match
`SUPABASE_STORAGE_BUCKET` (default `resumes`). The backend authenticates with the
service-role key, which bypasses row-level security, so the bucket must stay
private and that key must never reach the frontend. The object path is a
backend-relative key (`resumes/{user_id}/{uuid}.pdf`); `Resume.file_path` stores
that key, never an absolute path, which is what keeps the database portable across
backends. A quick way to confirm it end to end after deploy: sign in, upload a
resume, then open it — a round-trip through `save` and `read`.

> **The `supabase` version could not be resolved or tested in the build
> environment**, so `requirements.txt` pins it as a `>=2.6,<3` range. After your
> first `pip install`, run `pip freeze | grep -i supabase` and pin the exact
> version for reproducible builds.

Once it exists, bucket contents still need their own backup: object storage
protects against hardware failure, not against a bug that deletes the wrong key.
Enable bucket versioning if available, or sync the bucket to separate storage on
the same schedule as the database dump.

### Environment

* `.env` is gitignored (`backend/.env`, `frontend/.env`). Keep it that way, and
  keep the real values in a secret manager — the platform's own, or a dedicated
  one. Never in the repo, an issue, or a chat message.
* **Keep an offline copy of `SECRET_KEY`.** Losing it is not catastrophic and it
  is not a data loss: it invalidates every signed token, so every user is logged
  out and has to sign in again. Annoying, survivable, no support ticket you can't
  answer honestly.
* That property is also a **tool**. Rotating `SECRET_KEY` deliberately is the way
  to force a global logout — the correct response to a suspected token leak.
  Because there is no shared session store, it is the *only* mechanism that
  invalidates every outstanding token at once. Know it is there before you need it.
* Record which values are irreplaceable (`SECRET_KEY`, `SUPABASE_SERVICE_ROLE_KEY`,
  `RESEND_API_KEY`) versus which can simply be regenerated from a provider
  dashboard. In an incident that distinction is the difference between a
  five-minute recovery and a long afternoon.

### Recovery checklist

Rebuilding from nothing — no running instance, no container, only backups and the
repository:

1. **Provision the database.** New Supabase project (or Postgres instance). Note
   the connection string and the connection ceiling.
2. **Restore the data.** `pg_restore --clean --if-exists -d "$DATABASE_URL" career-YYYY-MM-DD.dump`.
   Confirm row counts against what you expect before moving on.
3. **Reconcile the schema version.** Run `alembic current`. A restored dump
   carries its `alembic_version` table with it, so this should already report the
   revision the dump was taken at. If it reports nothing, the dump came from a
   `create_all` database — re-read §3 before considering `alembic stamp head`.
4. **Apply migrations.** `alembic upgrade head` to catch up from the dump's
   revision to `a2b3c4d5e6f7`.
5. **Restore the environment.** Retrieve `.env` values from the secret manager.
   Use the *original* `SECRET_KEY` if you have it — a new one logs everyone out on
   top of whatever incident you are already handling.
6. **Restore uploads.** Re-point at the Supabase bucket, or restore it from your
   own copy. Files are not in the database dump.
7. **Deploy the backend.** Set `ENVIRONMENT=production` and let `validate()` check
   your work — if it raises, it just caught a mistake you made under pressure.
8. **Rebuild and deploy the frontend.** `VITE_API_URL=https://... npm run build`.
   The API origin may have changed; if so, update `CORS_ORIGINS` to match the
   frontend's origin too.
9. **Verify.** `curl https://api.example.com/health` and read the whole report:
   database `up`, storage `up` on the right backend, email provider `resend` and
   not `dev`, environment `production`.
10. **Exercise a real path end to end.** Sign in, upload a resume, open it. Health
    checks confirm dependencies answer; only a real request confirms the app works.

Time this drill once against a scratch environment. The number you get is your
actual recovery time, and it is the only honest input to any availability promise.

---

## 9. Rollback

Redeploy the previous image or build. The application layer is stateless, so
reverting the backend and rebuilding the frontend from the previous commit is
straightforward.

**The database is the part that does not roll back.** Alembic revisions here do
define `downgrade()` — most were autogenerated and drop the columns, indexes, and
tables their `upgrade()` added — but **do not treat that as a reliable undo**:

* **Downgrades are never tested.** Nothing runs them: not the test suite, and
  there is no CI. They have the same untested status as the upgrades, minus even
  the manual attention the upgrade path gets on deploy day.
* **A downgrade that works still destroys data.** `op.drop_column` is not an
  undo; it is a delete. Everything written to that column since the upgrade is
  gone, and no amount of correctness in the migration script changes that.
* **Some downgrades are lossy in ways that will not fail loudly.** Look at
  `30c5cbe6d295`, whose downgrade re-adds `users.password` as `nullable=False`
  with no server default — on a table with rows, that errors outright rather than
  quietly corrupting, which is the good case. `a2b3c4d5e6f7` re-adds settings
  columns with defaults, silently replacing whatever the real values had been.
  The failure modes vary per revision, and you cannot generalise.

So: **read the specific `downgrade()` you are about to run, in full, before you
run it**, and test it against a restored scratch database first. In practice the
safer recovery from a bad migration is to roll the *application* back to the
previous build and leave the schema forward — additive migrations (a new nullable
column, a new table) are usually invisible to the older code, which is a large
part of why additive migrations are worth preferring in the first place. Reach
for `downgrade` only when you have read it, tested it, and taken a fresh dump
minutes before.

---

## Related documents

* [`docs/security.md`](../security.md) — rate-limit budgets, auth model, and the
  Stage 16 vulnerability log.
* [`docs/known-limitations.md`](../known-limitations.md) — accepted trade-offs.
