# Career

An AI-assisted job-search platform: store resumes, score them for ATS
compatibility, match them against job descriptions, track applications, manage
contacts, and run cold-email campaigns — with a dashboard and analytics over the
whole thing.

**Status:** v1.0.0 — deploy-ready. Stages 1–17 complete. The repository carries
everything needed to deploy (Supabase storage backend, CI, `render.yaml`,
`frontend/vercel.json`); the live deploy itself is run by the operator against
their own Vercel / Render / Supabase / Resend accounts. See
[docs/deployment/README.md](docs/deployment/README.md).

---

## Contents

| Document | What's in it |
| --- | --- |
| [docs/architecture/overview.md](docs/architecture/overview.md) | How the layers fit together, and why |
| [docs/api/README.md](docs/api/README.md) | All 90 endpoints, auth, error shape |
| [docs/database/schema.md](docs/database/schema.md) | Tables, keys, cascades, migrations |
| [docs/deployment/README.md](docs/deployment/README.md) | Deploying, plus backup & recovery |
| [docs/security.md](docs/security.md) | Security posture, and what Stage 16 fixed |
| [docs/known-limitations.md](docs/known-limitations.md) | What is deliberately not done yet |
| [CHANGELOG.md](CHANGELOG.md) | Release notes, starting with v1.0.0 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Conventions and workflow |

---

## Stack

**Frontend** — React 19, Vite 8, Tailwind 4, React Router 7, React Hook Form +
Zod, Radix primitives. Charts are hand-rolled dependency-free SVG; there is no
chart library.

**Backend** — FastAPI, SQLAlchemy 2, Alembic, Pydantic 2, PyJWT, bcrypt.
PDF/DOCX parsing via PyMuPDF and python-docx. Email via Resend.

**Database** — PostgreSQL (Supabase in production; SQLite in the test suite).

---

## Features

- Authentication — signup, email verification by OTP, login, password reset,
  bulk session revocation
- Resume management — upload (PDF/DOCX), preview, download, rename, active resume
- ATS compatibility checks and scoring, with PDF reports and history
- Job description upload, parsing, analysis, and resume matching
- Application tracker — status, notes, search, filters, sorting, pagination
- Contact management — import/export (CSV/XLSX), deduplication, bulk actions
- Cold email campaigns — templates, scheduling, daily limits, retries, logs
- Dashboard and analytics, with data export
- Settings — profile, photo, preferences, notifications, data export, account
  deletion

---

## Quick start

Requires Python 3.13+ and Node 20+.

### Backend

```bash
cd backend
python -m venv venv
./venv/bin/pip install -r requirements.txt

cp .env.example .env          # then fill it in — see below
./venv/bin/alembic upgrade head
./venv/bin/uvicorn app.main:app --reload
```

API on <http://127.0.0.1:8000>. Interactive docs at `/docs`.

At minimum `.env` needs `DATABASE_URL` and `SECRET_KEY`. Generate a key with:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(64))'
```

Leave `ENVIRONMENT=development` locally. Without an email provider configured,
OTP codes are printed to the backend console so you can complete signup and
password-reset flows offline. Every variable is documented in
[`backend/.env.example`](backend/.env.example).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App on <http://localhost:5173>. It expects the API at `http://127.0.0.1:8000`;
override with `VITE_API_URL`. That origin must also appear in the backend's
`CORS_ORIGINS`.

---

## Tests

```bash
# Backend — both suites
cd backend && ./venv/bin/python tests/run_all.py

# Backend — pytest suite only
./venv/bin/python -m pytest tests/suite -q
./venv/bin/python -m pytest tests/suite -m security     # security regressions
./venv/bin/python -m pytest tests/suite --cov=app

# Backend — a single Stage 1-15 verification script
./venv/bin/python tests/test_settings_stage15.py

# Frontend
cd frontend && npm test
npm run test:coverage
```

Two backend suites exist on purpose. `tests/suite/` is the pytest suite. The
`tests/test_*_stage<N>.py` scripts are standalone programs from Stages 1-15: each
swaps the global SQLAlchemy engine at import time, so they must run one per
process. `tests/run_all.py` runs both correctly.

---

## Health

| Endpoint | Purpose |
| --- | --- |
| `GET /health/live` | Liveness. Touches nothing; 200 while the process runs. |
| `GET /health/ready` | Readiness. 503 when the database is unreachable. |
| `GET /health` | Full dependency report (database, storage, email). |

---

## Layout

```
backend/
  app/
    api/routes/      thin HTTP handlers
    services/        business logic
    repositories/    data access, always scoped by user_id
    models/          SQLAlchemy models
    schemas/         Pydantic request/response models
    core/            config, logging
    middleware/      request context, rate limiting
    exceptions/      exception handlers
    database/        engine, session, migrations
    utils/           parsing, security helpers
  tests/
    suite/           pytest suite
    test_*_stage*.py Stage 1-15 verification scripts
frontend/
  src/
    pages/           route-level screens
    components/      feature components + ui/ primitives
    services/        API clients (fetch + Bearer token)
    context/         AuthContext
    constants/       api.js, routes.js
docs/
```

---

## License

Released under the [MIT License](LICENSE). Update the copyright holder in
`LICENSE` to the real owner before publishing.
