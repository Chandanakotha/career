# Career

A full-stack job-search platform. It checks your resume for ATS systems, compares it with many job descriptions, tracks your applications and sends cold emails from your own Gmail.

**[Open the demo](https://career-alpha-five.vercel.app/demo)**: one click, no account needed. It uses sample data for a made-up person.

![Match analysis for one job](docs/images/match.jpg)

## Highlights

- **Compare one resume with many jobs.** Each job gets a score out of 100, the reasons behind it and the skills that are missing.
- **Scores you can explain.** Matching uses clear weighted rules, not a black box: skills, keywords, experience and education each have a visible share.
- **ATS checker** for PDF and DOCX resumes, with suggested fixes and a PDF report.
- **Application tracker** with status, notes, search and filters.
- **Cold emails** through the user's own Gmail, with templates, scheduling and daily limits.
- **Tested.** Backend tests, frontend tests, and database migrations checked against a real PostgreSQL on every push.

| ATS report | Dashboard |
| --- | --- |
| ![ATS report](docs/images/ats.jpg) | ![Dashboard](docs/images/dashboard.jpg) |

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

- Authentication — instant signup (no email verification), login, bulk session
  revocation. **The app sends no email and depends on no mail service.**
- Password recovery — **email-free recovery codes**: a one-time code is issued at
  signup and used to reset a forgotten password with no email required
- Resume management — upload (PDF/DOCX), preview, download, rename, active resume
- ATS compatibility checks and scoring, with PDF reports and history
- Job description upload, parsing, analysis, and resume matching
- Application tracker — status, notes, search, filters, sorting, pagination
- Contact management — import/export (CSV/XLSX), deduplication, bulk actions
- Cold email campaigns — **sent from the user's own Gmail** (Google OAuth + Gmail
  API), templates, scheduling, daily limits, bulk-send count, retries, logs
- Dashboard and analytics, with data export
- Read-only demo at `/demo`, answered from recorded backend responses (`frontend/src/demo`)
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

Leave `ENVIRONMENT=development` locally. **No email/mail service is required at
all** — there is no `RESEND_API_KEY`, SMTP, or domain email to configure. Signup
creates an active account immediately, and password reset uses recovery codes.
Every variable is documented in [`backend/.env.example`](backend/.env.example).

#### Password recovery (no email)

Signup creates the account immediately (no email verification) and returns a
one-time **recovery code**, shown once in the UI. To reset a forgotten password:
go to **Forgot Password**, enter your email + recovery code, then set a new
password. A fresh recovery code is issued after each reset. Signed in? Rotate the
code any time via `POST /api/auth/recovery/regenerate`.

#### Gmail cold email (Google Cloud setup)

Cold emails are sent from each user's own Gmail account (never from Resend). This
needs a Google Cloud OAuth client — leave the vars unset to hide the feature.

1. Google Cloud Console → create/select a project → **enable the Gmail API**.
2. **OAuth consent screen**: External; add the scope
   `https://www.googleapis.com/auth/gmail.send` (plus `openid`, `email`); add your
   Google account as a test user while unverified.
3. **Credentials → Create OAuth client ID → Web application**. Add an Authorized
   redirect URI equal to `GOOGLE_OAUTH_REDIRECT_URI`
   (`http://localhost:8000/api/gmail/callback` locally).
4. Put the client ID/secret in `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`, set
   `FRONTEND_URL`, and (optionally) `GMAIL_TOKEN_ENCRYPTION_KEY`.
5. In the app: **Cold Email → Campaign → Connect Gmail**, then pick the "number of
   emails to send" and Send. Stored OAuth tokens are encrypted at rest.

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
# Backend: all suites (on Windows, set PYTHONUTF8=1 first)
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

Released under the [MIT License](LICENSE).

## Author

**Chandana Kotha** | [Portfolio](https://chandanakotha.vercel.app)
