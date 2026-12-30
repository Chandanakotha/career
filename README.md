# Career

[![Tests](https://github.com/Chandanakotha/career/actions/workflows/ci.yml/badge.svg)](https://github.com/Chandanakotha/career/actions/workflows/ci.yml)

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

## Built with

| Part | Tools |
| --- | --- |
| Frontend | React 19, Vite, Tailwind CSS 4, React Router, React Hook Form, Zod |
| Backend | Python, FastAPI, SQLAlchemy 2, Alembic, Pydantic |
| Database | PostgreSQL |
| Documents | PyMuPDF, python-docx |
| Sign-in and email | JWT, bcrypt, Gmail API with Google sign-in |
| Checks | Pytest, Vitest, ESLint, GitHub Actions |

## How it works

The API has three layers: **routes** handle requests, **services** hold the rules, and **repositories** talk to the database. Every query is limited to the signed-in user.

The match score uses fixed rules, not a language model. The same resume and job always give the same score, and the app can show where each point came from.

More detail: [architecture](docs/architecture.md) and [deployment](docs/deployment.md).

## Run it

You need Python 3.13 and Node.js 20 or newer.

**API**

```bash
git clone https://github.com/Chandanakotha/career.git
cd career/backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # set DATABASE_URL and SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload
```

The API runs at http://127.0.0.1:8000, with interactive documentation at `/docs`.

**Website**

```bash
cd career/frontend
npm install
npm run dev
```

Open http://localhost:5173.

Sending emails is optional and needs a Google OAuth client. The steps are in `backend/.env.example`.

## Tests

```bash
cd backend && python tests/run_all.py     # Windows: run "set PYTHONUTF8=1" first
cd frontend && npm test
```

## Folders

```
backend/app/        API: routes, services, repositories, models, migrations
backend/tests/      backend tests
frontend/src/       website: pages, components, services, demo
docs/               architecture and deployment
```

## Limits

- Skills are matched from a fixed list, so an unusual name for a skill can be missed.
- Rate limits are kept in memory, so they count separately on each server.
- It is used by me and a friend. It has not been tested with many users.

## Next steps

- Compare meaning, not only words, with text embeddings
- Move rate limits and scheduled emails to Redis

## License

[MIT](LICENSE)

## Author

**Chandana Kotha** | [Portfolio](https://chandanakotha.vercel.app)
