"""Stage 10 verification — Application Tracker.

Drives the full API over a temporary SQLite DB: auto-creation from Stage 9 apply,
unapply removal, search, filters, sorting, pagination, status + notes updates,
summary cards and ownership security.

    ./venv/bin/python tests/test_applications_stage10.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="apps_stage10_")
os.environ["UPLOAD_DIR"] = _tmp

import app.database.session as session_mod  # noqa: E402

_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
_TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
session_mod.engine = _engine
session_mod.SessionLocal = _TestingSession

import app.database.base  # noqa: E402,F401
from app.database.session import Base  # noqa: E402
from app.api import dependencies as deps  # noqa: E402

deps.SessionLocal = _TestingSession
Base.metadata.create_all(bind=_engine)

import app.services.storage as storage_mod  # noqa: E402
storage_mod._backend = None

from starlette.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.api.dependencies import get_db, get_current_user  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.application import Application  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402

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


def make_resume_pdf():
    doc = fitz.open()
    page = doc.new_page()
    for i, ln in enumerate([
        "Jordan Blake", "jordan@example.com",
        "SKILLS", "Python, React, FastAPI, PostgreSQL, Docker",
        "EXPERIENCE", "5 years building APIs.", "EDUCATION", "Bachelor of Science",
    ]):
        page.insert_text((60, 60 + i * 20), ln, fontsize=12)
    return doc.tobytes()


def seed(email):
    db = _TestingSession()
    try:
        user = User(full_name="U", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(user); db.commit(); db.refresh(user)
        ResumeService(db).upload(
            user_id=user.id, filename="r.pdf", content_type="application/pdf",
            data=make_resume_pdf(), resume_name="My Resume",
        )
        return user.id
    finally:
        db.close()


def as_user(user_id):
    db = _TestingSession()
    try:
        user = db.get(User, user_id)
    finally:
        db.close()
    app.dependency_overrides[get_current_user] = lambda: user


def upload_and_apply(client, company, title, jd_text="Requirements: Python, React, FastAPI. 3+ years."):
    jd = client.post("/api/jobs/upload", data={"jd_text": jd_text, "company_name": company, "job_title": title}).json()
    client.post("/api/jobs/match", json={})  # produce a match so score snapshot exists
    client.post(f"/api/jobs/{jd['id']}/apply")
    return jd["id"]


def test_api():
    client = TestClient(app)
    user_id = seed("owner10@example.com")
    other_id = seed("intruder10@example.com")
    as_user(user_id)

    print("\n[Auto-creation from Stage 9 apply]")
    jd1 = upload_and_apply(client, "Acme", "Backend Engineer")
    jd2 = upload_and_apply(client, "Globex", "Frontend Engineer")
    jd3 = upload_and_apply(client, "Initech", "Platform Engineer")
    lst = client.get("/api/applications").json()
    check(lst["total"] == 3, f"3 applications auto-created (got {lst['total']})")
    acme = next(a for a in lst["applications"] if a["company_name"] == "Acme")
    check(acme["status"] == "Applied", "auto-created status = Applied")
    check(acme["applied_date"] is not None, "applied_date auto-filled")
    check(acme["match_score"] is not None, "match score snapshotted from Stage 9")
    check(acme["jd_id"] == jd1, "application links back to the JD")

    print("\n[Unmark applied removes the record]")
    client.delete(f"/api/jobs/{jd3}/apply")
    check(client.get("/api/applications").json()["total"] == 2, "unmark deletes the application")

    print("\n[No duplicate on re-apply]")
    client.post(f"/api/jobs/{jd1}/apply")
    check(client.get("/api/applications").json()["total"] == 2, "re-apply does not duplicate")

    app_id = acme["id"]

    print("\n[PATCH status]")
    st = client.patch(f"/api/applications/{app_id}/status", json={"status": "Technical Interview"})
    check(st.status_code == 200 and st.json()["status"] == "Technical Interview", "status updated")
    bad = client.patch(f"/api/applications/{app_id}/status", json={"status": "Nonsense"})
    check(bad.status_code == 422, "invalid status rejected")

    print("\n[PUT update — notes + job link]")
    up = client.put(f"/api/applications/{app_id}", json={"notes": "Interview on Monday", "job_link": "https://acme.com/jobs/1"})
    check(up.status_code == 200 and up.json()["notes"] == "Interview on Monday", "notes saved")
    check(up.json()["job_link"] == "https://acme.com/jobs/1", "job link saved")
    check(client.get(f"/api/applications/{app_id}").json()["notes"] == "Interview on Monday", "notes persist")

    print("\n[Summary cards]")
    summ = client.get("/api/applications").json()["summary"]
    check(summ["total"] == 2, "summary total correct")
    check(summ["interviews"] == 1, "interviews count reflects Technical Interview")
    check(0 <= summ["response_rate"] <= 100, f"response rate within range ({summ['response_rate']})")
    # Move Globex to Offer Received, check summary updates.
    globex = next(a for a in client.get("/api/applications").json()["applications"] if a["company_name"] == "Globex")
    client.patch(f"/api/applications/{globex['id']}/status", json={"status": "Offer Received"})
    summ2 = client.get("/api/applications").json()["summary"]
    check(summ2["offers"] == 1, "summary updates automatically (offers=1)")

    print("\n[Search]")
    sr = client.get("/api/applications?search=acme").json()
    check(sr["total"] == 1 and sr["applications"][0]["company_name"] == "Acme", "search by company")
    partial = client.get("/api/applications?search=engin").json()
    check(partial["total"] == 2, "partial search matches job titles")
    by_status = client.get("/api/applications/search?q=interview").json()
    check(by_status["total"] == 1, "search endpoint matches by status text")

    print("\n[Filters]")
    fi = client.get("/api/applications?status=Interview").json()
    check(fi["total"] == 1 and fi["applications"][0]["status"] == "Technical Interview", "status-group filter")
    fo = client.get("/api/applications?status=Offer").json()
    check(fo["total"] == 1, "offer filter")
    fc = client.get("/api/applications?company=globex").json()
    check(fc["total"] == 1, "company filter (partial)")
    today = date.today().isoformat()
    fdate = client.get(f"/api/applications?date_from={today}").json()
    check(fdate["total"] == 2, "date_from filter includes today's applications")
    future = (date.today() + timedelta(days=1)).isoformat()
    fnone = client.get(f"/api/applications?date_from={future}").json()
    check(fnone["total"] == 0, "date_from in the future excludes all")

    print("\n[Sorting]")
    az = client.get("/api/applications?sort=company_az").json()["applications"]
    check([a["company_name"] for a in az] == sorted(a["company_name"] for a in az), "company A-Z sort")
    za = client.get("/api/applications?sort=company_za").json()["applications"]
    check([a["company_name"] for a in za] == sorted((a["company_name"] for a in za), reverse=True), "company Z-A sort")
    sd = client.get("/api/applications?sort=score_desc").json()["applications"]
    scores = [a["match_score"] for a in sd if a["match_score"] is not None]
    check(scores == sorted(scores, reverse=True), "score_desc sort")

    print("\n[Pagination]")
    pg = client.get("/api/applications?page=1&page_size=1").json()
    check(len(pg["applications"]) == 1 and pg["total"] == 2, "pagination limits page size, total unaffected")

    print("\n[Delete]")
    d = client.delete(f"/api/applications/{app_id}")
    check(d.status_code == 200 and client.get("/api/applications").json()["total"] == 1, "delete removes application")

    print("\n[Error handling]")
    check(client.get("/api/applications/999999").status_code == 404, "missing application -> 404")
    check(client.patch("/api/applications/999999/status", json={"status": "Applied"}).status_code == 404, "status on missing app -> 404")

    print("\n[Security — ownership]")
    remaining = client.get("/api/applications").json()["applications"][0]["id"]
    as_user(other_id)
    check(client.get("/api/applications").json()["total"] == 0, "other user sees none of owner's applications")
    check(client.get(f"/api/applications/{remaining}").status_code == 404, "other user cannot read owner's application")
    check(client.patch(f"/api/applications/{remaining}/status", json={"status": "Selected"}).status_code == 404, "other user cannot update owner's application")
    check(client.delete(f"/api/applications/{remaining}").status_code == 404, "other user cannot delete owner's application")


if __name__ == "__main__":
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
