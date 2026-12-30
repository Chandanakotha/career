# Deployment

## Database (Supabase)

1. Create a project and copy the connection link.
2. For file storage, create a private bucket named `resumes`.

## API (Render)

`render.yaml` describes the service. In the dashboard choose **New > Blueprint** and select this repository, or create a web service with:

| Setting | Value |
| --- | --- |
| Root directory | `backend` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers` |

Environment variables (all of them are explained in `backend/.env.example`):

| Name | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DATABASE_URL` | `postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres` |
| `SECRET_KEY` | A random text of at least 32 characters |
| `CORS_ORIGINS` | The address of the website |
| `STORAGE_BACKEND` | `supabase`, so that uploads survive a restart |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | From the Supabase settings |

Create or update the tables from `backend/`:

```bash
alembic upgrade head
```

In production the app never creates tables by itself. GitHub Actions tests every migration on a real PostgreSQL first.

## Website (Vercel)

Root directory `frontend`. Set `VITE_API_URL` to the address of the API.

## Checks

| Address | Meaning |
| --- | --- |
| `/health/live` | The server is running |
| `/health/ready` | The server can reach the database |
| `/health` | Details about the database and storage |
