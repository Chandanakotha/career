# Contributing

## Setup

See the [README](README.md#quick-start). Short version:

```bash
cd backend && python -m venv venv && ./venv/bin/pip install -r requirements.txt
cp .env.example .env      # fill in DATABASE_URL and SECRET_KEY
./venv/bin/alembic upgrade head

cd ../frontend && npm install
```

## Before you open a PR

```bash
cd backend && ./venv/bin/python tests/run_all.py     # both backend suites
cd frontend && npm test && npm run lint && npm run build
```

There is **no CI** yet (`.github/workflows/` is empty), so this is not a
formality — nothing else will catch it.

---

## Backend conventions

**Layering is the main rule.** Routes are thin, services hold the logic,
repositories do data access:

```
app/api/routes/   parse the request, call a service, translate errors
app/services/     business logic; constructor takes `db`
app/repositories/ queries; ALWAYS scoped by user_id
```

- **Services raise `ResumeServiceError(status_code, detail)`**, never
  `HTTPException`. The name is a historical misnomer — it is the app-wide domain
  error, raised by contacts, jobs, email, settings, analytics and applications
  alike. It lives in `app/services/resume_service.py`.
- **Repositories scope every query by `user_id`.** The one exception is
  `JDMatchRepository`, which keys on `resume_id`/`jd_id` because `jd_matches` has
  no `user_id` column; ownership is enforced one step earlier by callers passing
  ids from user-scoped lookups. If you add a caller there, preserve that.
- **`app/api/routes/auth.py` is the exception to the layering** — it holds its
  logic in the route and raises `HTTPException` directly. Don't copy the pattern;
  don't refactor it casually either, since several of its branches are
  security-critical (see [docs/security.md](docs/security.md)).
- Errors are also caught globally by `app/exceptions/handlers.py`. The existing
  per-route `except ResumeServiceError` blocks still run first and are redundant
  but harmless.

**Logging.** Use `get_logger(__name__)` and put structured data in `extra=`, not
in the message string:

```python
logger.info("resume uploaded", extra={"user_id": user.id, "resume_id": resume.id})
```

Fields whose names look like credentials are redacted automatically — but only
those passed via `extra=`. A secret interpolated into the message is invisible to
the filter. Never log an OTP, token, or password.

**Never use `print()`** for anything that runs in production. The one sanctioned
exception is the development OTP echo in `app/services/email.py`, which is hard
-gated on `ENVIRONMENT != production`.

## Frontend conventions

- Services use `fetch` with a Bearer token from `localStorage`. **Not axios** —
  `lib/axios.js` is empty; don't revive it.
- Endpoints go in `src/constants/api.js`, routes in `src/constants/routes.js`.
- UI primitives live in `src/components/ui/`. Reuse before adding.
- **There is no chart library.** Charts are hand-rolled dependency-free SVG in
  `components/dashboard/charts/` (BarChart, DonutChart, Sparkline) and
  `components/analytics/charts/` (TrendLineChart, HorizontalBarChart). Extend
  those rather than adding recharts.
- **Every form control needs a label association** (`htmlFor` → the input's
  `id`). A caption that merely sits above an input is invisible to a screen
  reader. `getByLabelText` in a test is the cheapest way to prove it. 22 of these
  are still outstanding — see
  [docs/known-limitations.md](docs/known-limitations.md#accessibility).

### eslint gotchas

`react-hooks` v7 errors on synchronous `setState` inside an effect — use the
async-run pattern. To seed a dialog's draft state from props, render the form as
a child that only mounts while the dialog is open, rather than re-syncing via an
effect.

---

## Tests

**Backend.** New tests go in `tests/suite/` (pytest). Fixtures are in
`tests/suite/conftest.py`: `client`, `db`, `make_user`, `auth_headers`.

Never `import` anything from `conftest.py` in a test module — pytest already
loads it under its own name, and importing it again re-runs its module-level
engine swap, leaving the app pointed at a second, schema-less database. The
symptom is `no such table: users`, nowhere near the cause. Shared constants live
in `tests/suite/constants.py` for exactly this reason.

The `tests/test_*_stage<N>.py` scripts are the Stage 1-15 verification programs.
Each swaps the global engine at import, so they only work one-per-process:

```bash
./venv/bin/python tests/test_settings_stage15.py    # correct
./venv/bin/python -m pytest tests/                  # WRONG — they clobber each other
```

`pytest.ini` therefore restricts collection to `tests/suite`. Use
`tests/run_all.py` to run everything.

Tests that pin a fixed vulnerability get `@pytest.mark.security` (`pytest -m
security`). **Don't relax one to make a refactor pass** — the assertion is the
security property, not a detail of the implementation.

**Frontend.** Vitest + Testing Library, colocated as `*.test.jsx`. `fetch` is
stubbed to throw in `src/test/setup.js`, so a test that forgets to mock it fails
at the call site instead of hitting the network.

---

## Database

Alembic owns the schema. After changing a model:

```bash
./venv/bin/alembic revision --autogenerate -m "what changed"
./venv/bin/alembic upgrade head
```

Read the generated file before committing it — autogenerate misses things.

Two traps worth knowing:

- **Migrations target Postgres and fail on SQLite** (revision `c7d8e9f0a1b2` uses
  `ALTER COLUMN ... DROP DEFAULT`), so you cannot validate the chain end-to-end
  locally. Test a single revision against a hand-built old schema.
- **The test suite never runs migrations** — it uses `create_all`. So a broken
  migration passes every test and fails on deploy. Check your revision by hand.

Use `sa.true()`/`sa.false()` for a boolean `server_default`; a literal
`text('1')` is rejected by Postgres for a boolean column.
