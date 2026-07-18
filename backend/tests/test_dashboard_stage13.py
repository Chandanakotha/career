"""Stage 13 verification — Dashboard aggregation.

Drives the /api/dashboard endpoints over a temporary SQLite DB against seeded
data from every module (resume, ATS score, JD + match, application, contacts,
campaign) and checks the aggregated figures, activity feed, notifications, tips,
charts, recent items, global search and per-user isolation.

    ./venv/bin/python tests/test_dashboard_stage13.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="dash_stage13_")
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
from app.models.email_contact import EmailContact  # noqa: E402
from app.models.email_campaign import Campaign, EmailLog  # noqa: E402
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
        "Jordan Blake", "jordan@example.com", "linkedin.com/in/jordan",
        "SKILLS", "Python, React, FastAPI, PostgreSQL, Docker",
        "EXPERIENCE", "5 years building APIs.", "EDUCATION", "Bachelor of Science",
    ]):
        page.insert_text((60, 60 + i * 20), ln, fontsize=12)
    return doc.tobytes()


def seed_user(email):
    db = _TestingSession()
    try:
        user = User(full_name="Jordan Blake", email=email, hashed_password="x",
                    is_active=True, is_verified=True)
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


def seed_contacts_and_campaign(user_id):
    db = _TestingSession()
    try:
        contacts = [
            EmailContact(user_id=user_id, name="Alice HR", email="alice@acme.com",
                         company="Acme", status="Mailed"),
            EmailContact(user_id=user_id, name="Bob Recruiter", email="bob@globex.com",
                         company="Globex", status="Failed"),
            EmailContact(user_id=user_id, name="Cara Lead", email="cara@initech.com",
                         company="Initech", status="Not Mailed"),
        ]
        db.add_all(contacts)
        campaign = Campaign(user_id=user_id, trigger="send_now", status="completed",
                            attempted=2, sent=1, failed=1)
        db.add(campaign); db.commit(); db.refresh(campaign)
        db.add_all([
            EmailLog(user_id=user_id, campaign_id=campaign.id, recipient="alice@acme.com", status="sent"),
            EmailLog(user_id=user_id, campaign_id=campaign.id, recipient="bob@globex.com",
                     status="failed", failure_reason="bounce"),
        ])
        db.commit()
    finally:
        db.close()


def upload_match_apply(client, company, title):
    jd = client.post("/api/jobs/upload", data={
        "jd_text": "Requirements: Python, React, FastAPI. 3+ years experience building scalable APIs.",
        "company_name": company, "job_title": title,
    }).json()
    client.post("/api/jobs/match", json={})
    client.post(f"/api/jobs/{jd['id']}/apply")
    return jd["id"]


def main():
    client = TestClient(app)
    user_id = seed_user("dash13@example.com")
    other_id = seed_user("intruder13@example.com")
    as_user(user_id)

    # Seed module data for the primary user.
    client.post("/api/ats/score", json={"force": True})       # 1 ATS score report
    upload_match_apply(client, "Acme", "Backend Engineer")
    upload_match_apply(client, "Globex", "Frontend Engineer")
    seed_contacts_and_campaign(user_id)

    print("\n[GET /api/dashboard — envelope]")
    resp = client.get("/api/dashboard")
    check(resp.status_code == 200, f"200 OK (got {resp.status_code})")
    data = resp.json()
    for key in ("user", "stats", "ats", "jobs", "applications", "email",
                "recent_items", "charts", "activity", "notifications", "tips"):
        check(key in data, f"payload has '{key}'")
    check(data["user"]["full_name"] == "Jordan Blake", "user name surfaced")

    print("\n[Statistics]")
    s = data["stats"]
    check(s["total_resumes"] == 1, f"total_resumes == 1 (got {s['total_resumes']})")
    check(s["active_resume"] == "My Resume", "active_resume name")
    check(s["total_ats_reports"] == 1, f"total_ats_reports == 1 (got {s['total_ats_reports']})")
    check(s["average_ats_score"] > 0, f"average_ats_score > 0 (got {s['average_ats_score']})")
    check(s["total_job_descriptions"] == 2, f"total JDs == 2 (got {s['total_job_descriptions']})")
    check(s["applications"] == 2, f"applications == 2 (got {s['applications']})")
    check(s["contacts"] == 3, f"contacts == 3 (got {s['contacts']})")
    check(s["emails_sent"] == 1, f"emails_sent == 1 (got {s['emails_sent']})")
    check(s["emails_failed"] == 1, f"emails_failed == 1 (got {s['emails_failed']})")
    check(s["pending_emails"] == 1, f"pending_emails == 1 (got {s['pending_emails']})")

    print("\n[ATS overview]")
    ats = data["ats"]
    check(ats["has_active_resume"] is True, "has active resume")
    check(ats["latest_score"] is not None, "latest_score present")
    check(ats["resume_name"] == "My Resume", "resume_name in overview")

    print("\n[Job matching overview]")
    jobs = data["jobs"]
    check(jobs["total_jds"] == 2, f"total_jds == 2 (got {jobs['total_jds']})")
    check(jobs["matched_count"] == 2, f"matched_count == 2 (got {jobs['matched_count']})")
    check(isinstance(jobs["top_matches"], list) and len(jobs["top_matches"]) == 2, "top_matches list")
    check("match_distribution" in jobs, "match_distribution present")

    print("\n[Applications overview]")
    apps = data["applications"]
    check(apps["total"] == 2, f"total == 2 (got {apps['total']})")
    check(apps["applied"] == 2, f"applied == 2 (got {apps['applied']})")
    check(len(apps["recent"]) == 2, "recent applications listed")

    print("\n[Cold email overview]")
    email = data["email"]
    check(email["total_contacts"] == 3, f"total_contacts == 3 (got {email['total_contacts']})")
    check(email["mailed"] == 1, f"mailed == 1 (got {email['mailed']})")
    check(email["failed"] == 1, f"failed == 1 (got {email['failed']})")
    check(email["latest_campaign"] is not None, "latest_campaign surfaced")

    print("\n[Charts]")
    charts = data["charts"]
    for ck in ("application_status", "ats_trend", "jd_match_distribution", "email_campaign_status"):
        check(ck in charts, f"chart '{ck}' present")
    total_email_chart = sum(x["value"] for x in charts["email_campaign_status"])
    check(total_email_chart == 3, f"email chart totals contacts (got {total_email_chart})")

    print("\n[Recent items]")
    ri = data["recent_items"]
    check(ri["latest_resume"] and ri["latest_resume"]["name"] == "My Resume", "latest_resume")
    check(ri["latest_ats_report"] is not None, "latest_ats_report")
    check(ri["latest_job_description"] is not None, "latest_job_description")
    check(ri["latest_application"] is not None, "latest_application")
    check(ri["latest_campaign"] is not None, "latest_campaign")

    print("\n[Recent activity]")
    check(len(data["activity"]) > 0, "activity feed non-empty")
    types = {a["type"] for a in data["activity"]}
    check("resume_uploaded" in types, "resume upload in activity")
    check("ats_completed" in types, "ats completion in activity")

    print("\n[Notifications & tips]")
    check(len(data["notifications"]) > 0, "notifications non-empty")
    notif_ids = {n["id"] for n in data["notifications"]}
    check("email-failed" in notif_ids, "failed-email notification raised")
    check("announcement-analytics" in notif_ids, "feature announcement present")
    check(len(data["tips"]) > 0, "tips non-empty")

    print("\n[GET /api/dashboard/stats | /activity | /notifications]")
    check(client.get("/api/dashboard/stats").json()["stats"]["contacts"] == 3, "/stats works")
    check(len(client.get("/api/dashboard/activity?limit=3").json()["activity"]) <= 3, "/activity honours limit")
    nresp = client.get("/api/dashboard/notifications").json()
    check("notifications" in nresp and "tips" in nresp, "/notifications shape")

    print("\n[Global search]")
    sr = client.get("/api/dashboard/search", params={"q": "Acme"}).json()
    check(sr["total"] > 0, f"search finds Acme (got {sr['total']})")
    labels = {r["type"] for r in sr["results"]}
    check("job" in labels or "application" in labels or "contact" in labels, "search spans modules")
    check(client.get("/api/dashboard/search", params={"q": "a"}).json()["total"] == 0, "short query returns nothing")

    print("\n[Security — per-user isolation]")
    as_user(other_id)
    other = client.get("/api/dashboard").json()
    check(other["stats"]["total_job_descriptions"] == 0, "other user sees no JDs")
    check(other["stats"]["contacts"] == 0, "other user sees no contacts")
    check(client.get("/api/dashboard/search", params={"q": "Acme"}).json()["total"] == 0,
          "other user's search finds nothing")

    print(f"\n{'='*50}\n  Passed: {_passed}   Failed: {_failed}\n{'='*50}")
    sys.exit(1 if _failed else 0)


if __name__ == "__main__":
    main()
