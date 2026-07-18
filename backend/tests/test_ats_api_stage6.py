"""Stage 6 HTTP integration test — the full ATS API path over a SQLite DB.

Exercises the real FastAPI app, auth dependency, services, repository and JSON
column end-to-end (Postgres is not reachable in this environment, so we bind the
app to a temporary SQLite database). Run with the project venv:

    ./venv/bin/python tests/test_ats_api_stage6.py
"""

from __future__ import annotations

import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

# --- Bind everything to a throwaway SQLite DB + temp upload dir BEFORE app import
_tmp = tempfile.mkdtemp(prefix="ats_stage6_")
os.environ["UPLOAD_DIR"] = _tmp

import app.database.session as session_mod  # noqa: E402

_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
# Redirect the app's engine/session to SQLite.
session_mod.engine = _engine
session_mod.SessionLocal = _TestingSession

import app.database.base  # noqa: E402,F401  (registers all models on Base.metadata)
from app.database.session import Base  # noqa: E402
from app.api import dependencies as deps  # noqa: E402

deps.SessionLocal = _TestingSession  # get_db() uses this
Base.metadata.create_all(bind=_engine)

from app.main import app  # noqa: E402
from app.api.dependencies import get_db, get_current_user  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402
from app.services.storage import get_storage  # noqa: E402
import app.services.storage as storage_mod  # noqa: E402

# Reset the storage singleton so it picks up the temp UPLOAD_DIR.
storage_mod._backend = None

_passed = 0
_failed = 0


def check(cond, label):
    global _passed, _failed
    if cond:
        _passed += 1
        print(f"  \033[32m✓\033[0m {label}")
    else:
        _failed += 1
        print(f"  \033[31m✗ {label}\033[0m")


def override_get_db():
    db = _TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def make_pdf_bytes():
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "Alex Johnson", "alex.johnson@example.com | (206) 555-0111",
        "linkedin.com/in/alexjohnson | github.com/alexj",
        "EXPERIENCE", "Senior Engineer at Globex, Jan 2020 to May 2024",
        "EDUCATION", "B.S. Computer Science, 2015 to 2019",
        "SKILLS", "Python, React, FastAPI, PostgreSQL",
    ]
    y = 60
    for ln in lines:
        page.insert_text((60, y), ln, fontsize=12)
        y += 22
    return doc.tobytes()


def seed_user_and_resume(email):
    db = _TestingSession()
    try:
        user = User(full_name="Test User", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        svc = ResumeService(db)
        resume = svc.upload(
            user_id=user.id,
            filename="alex.pdf",
            content_type="application/pdf",
            data=make_pdf_bytes(),
            resume_name="Alex Resume",
        )
        return user.id, resume.id
    finally:
        db.close()


def as_user(user_id):
    """Override auth to act as a specific user."""
    db = _TestingSession()
    try:
        user = db.get(User, user_id)
    finally:
        db.close()

    def _override():
        return user

    app.dependency_overrides[get_current_user] = _override


def run():
    client = TestClient(app)

    user_id, resume_id = seed_user_and_resume("owner@example.com")
    other_id, _ = seed_user_and_resume("intruder@example.com")

    # --- Analyze as the owner
    as_user(user_id)
    print("\n[POST /api/ats/analyze]")
    r = client.post("/api/ats/analyze", json={"resume_id": resume_id})
    check(r.status_code == 200, f"analyze returns 200 (got {r.status_code})")
    body = r.json()
    check(body["resume_id"] == resume_id, "report is for the requested resume")
    check("score" not in body and "ats_score" not in body, "no score field returned")
    check(set(body["summary"]) >= {"passed", "warning", "failed", "information"},
          "summary has all four categories")
    check(body["extracted"]["email"] == "alex.johnson@example.com", "email extracted via API")
    check(len(body["checks"]) > 10, f"multiple checks returned ({len(body['checks'])})")
    check(all(c["status"] in {"passed", "warning", "failed", "information"} for c in body["checks"]),
          "every check has a valid category")

    # --- Re-running analyze reuses cached parsed data (Stage 6 caches the analysis;
    #     GET /report now returns the Stage 7 *scored* report, covered separately).
    print("\n[POST /api/ats/analyze — cache reuse]")
    r2 = client.post("/api/ats/analyze", json={"resume_id": resume_id, "force": False})
    check(r2.status_code == 200, f"cached analyze returns 200 (got {r2.status_code})")
    check(r2.json()["resume_id"] == resume_id, "cached analysis matches resume")

    # --- Analyze the active resume implicitly (no resume_id)
    print("\n[POST /api/ats/analyze — active resume fallback]")
    r3 = client.post("/api/ats/analyze", json={})
    check(r3.status_code == 200, f"active-resume analyze returns 200 (got {r3.status_code})")
    check(r3.json()["resume_id"] == resume_id, "falls back to the active resume")

    # --- Security: another user cannot read this report or analyze this resume
    print("\n[Security — ownership enforced]")
    as_user(other_id)
    r4 = client.get(f"/api/ats/report/{resume_id}")
    check(r4.status_code == 404, f"other user gets 404 on report (got {r4.status_code})")
    r5 = client.post("/api/ats/analyze", json={"resume_id": resume_id})
    check(r5.status_code == 404, f"other user cannot analyze owner's resume (got {r5.status_code})")

    # --- Report for a resume never analyzed -> 404
    print("\n[GET report before analysis]")
    as_user(other_id)
    # intruder has their own resume; fetch its report before analyzing
    db = _TestingSession()
    try:
        from app.models.resume import Resume
        their_resume = db.query(Resume).filter(Resume.user_id == other_id).first()
    finally:
        db.close()
    r6 = client.get(f"/api/ats/report/{their_resume.id}")
    check(r6.status_code == 404, f"un-analyzed resume returns 404 (got {r6.status_code})")


if __name__ == "__main__":
    run()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
