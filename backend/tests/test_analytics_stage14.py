"""Stage 14 verification — Analytics.

Drives the /api/analytics endpoints over a temporary SQLite DB against seeded
data from every module (resume, ATS score history, JD + match, applications,
contacts, campaigns, email logs) and checks the aggregated figures, rates,
trends, filters, comparisons, insights/recommendations, exports and per-user
isolation.

Seed data is anchored to *relative* dates (N days before today) so the suite
does not rot as the calendar moves; anything that would be date-sensitive is
asserted structurally (totals across buckets) rather than by bucket label.

    ./venv/bin/python tests/test_analytics_stage14.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="analytics_stage14_")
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
from app.models.application import Application  # noqa: E402
from app.models.ats_score_report import ATSScoreReport  # noqa: E402
from app.models.email_campaign import Campaign, EmailLog  # noqa: E402
from app.models.email_contact import EmailContact  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402

_passed = 0
_failed = 0

TODAY = date.today()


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
        resume = ResumeService(db).upload(
            user_id=user.id, filename="r.pdf", content_type="application/pdf",
            data=make_resume_pdf(), resume_name="My Resume",
        )
        return user.id, resume.id
    finally:
        db.close()


def as_user(user_id):
    db = _TestingSession()
    try:
        user = db.get(User, user_id)
    finally:
        db.close()
    app.dependency_overrides[get_current_user] = lambda: user


# ATS history: three scored reports on the active resume, oldest -> newest.
# current=82, highest=82, lowest=60, average=70.7, trend=+12, total=3.
ATS_SEED = [(60, "Poor", 60), (70, "Fair", 30), (82, "Good", 5)]

# (company, title, days_ago, status, match_score) — 10 applications.
APP_SEED = [
    ("Acme", "Backend Engineer", 45, "Technical Interview", 90),
    ("Acme", "Backend Engineer", 44, "Final Interview", 88),
    ("Globex", "Frontend Engineer", 43, "Offer Received", 85),
    ("Initech", "Data Engineer", 7, "Selected", 92),
    ("Umbrella", "Backend Engineer", 6, "Waiting", 60),
    ("Umbrella", "QA Engineer", 5, "Waiting", 55),
    ("Stark", "DevOps Engineer", 4, "Rejected", 50),
    ("Wayne", "SRE", 3, "Applied", 65),
    ("Cyberdyne", "ML Engineer", 2, "Assessment Received", 70),
    ("Hooli", "Product Manager", 1, "Withdrawn", 40),
]


def seed_ats_history(user_id, resume_id):
    db = _TestingSession()
    try:
        for score, grade, days_ago in ATS_SEED:
            db.add(ATSScoreReport(
                user_id=user_id, resume_id=resume_id, score=score, grade=grade,
                report={"score": score, "grade": grade},
                created_at=datetime.utcnow() - timedelta(days=days_ago),
            ))
        db.commit()
    finally:
        db.close()


def seed_applications(user_id):
    db = _TestingSession()
    try:
        for company, title, days_ago, status, match in APP_SEED:
            db.add(Application(
                user_id=user_id, company_name=company, job_title=title,
                applied_date=TODAY - timedelta(days=days_ago),
                status=status, match_score=match,
            ))
        db.commit()
    finally:
        db.close()


def seed_contacts_and_emails(user_id):
    db = _TestingSession()
    try:
        db.add_all([
            EmailContact(user_id=user_id, name="Alice HR", email="alice@acme.com",
                         company="Acme", status="Mailed"),
            EmailContact(user_id=user_id, name="Bob Recruiter", email="bob@globex.com",
                         company="Globex", status="Mailed"),
            EmailContact(user_id=user_id, name="Cara Lead", email="cara@initech.com",
                         company="Initech", status="Failed"),
            EmailContact(user_id=user_id, name="Dan Eng", email="dan@stark.com",
                         company="Stark", status="Not Mailed"),
        ])
        campaign = Campaign(user_id=user_id, trigger="send_now", status="completed",
                            attempted=3, sent=2, failed=1,
                            finished_at=datetime.utcnow() - timedelta(days=3))
        retry = Campaign(user_id=user_id, trigger="retry", status="completed",
                         attempted=1, sent=1, failed=0,
                         finished_at=datetime.utcnow() - timedelta(days=1))
        db.add_all([campaign, retry]); db.commit(); db.refresh(campaign)
        db.add_all([
            EmailLog(user_id=user_id, campaign_id=campaign.id, recipient="alice@acme.com",
                     status="sent", sent_at=datetime.utcnow() - timedelta(days=3)),
            EmailLog(user_id=user_id, campaign_id=campaign.id, recipient="bob@globex.com",
                     status="sent", sent_at=datetime.utcnow() - timedelta(days=2)),
            EmailLog(user_id=user_id, campaign_id=campaign.id, recipient="cara@initech.com",
                     status="failed", failure_reason="bounce",
                     sent_at=datetime.utcnow() - timedelta(days=2)),
        ])
        db.commit()
    finally:
        db.close()


def upload_and_match(client, company, title):
    client.post("/api/jobs/upload", data={
        "jd_text": "Requirements: Python, React, FastAPI. 3+ years building scalable APIs.",
        "company_name": company, "job_title": title,
    })
    client.post("/api/jobs/match", json={})


def main():
    client = TestClient(app)
    user_id, resume_id = seed_user("analytics14@example.com")
    other_id, _ = seed_user("intruder14@example.com")
    as_user(user_id)

    seed_ats_history(user_id, resume_id)
    seed_applications(user_id)
    seed_contacts_and_emails(user_id)
    upload_and_match(client, "Acme", "Backend Engineer")
    upload_and_match(client, "Globex", "Frontend Engineer")

    print("\n[GET /api/analytics — envelope]")
    resp = client.get("/api/analytics")
    check(resp.status_code == 200, f"200 OK (got {resp.status_code})")
    data = resp.json()
    for key in ("user", "filters", "ats", "jobs", "applications", "emails",
                "performance", "trends", "insights", "recommendations",
                "comparison", "generated_at"):
        check(key in data, f"payload has '{key}'")
    check(data["user"]["full_name"] == "Jordan Blake", "user name surfaced")

    print("\n[ATS Analytics]")
    ats = data["ats"]
    check(ats["current_score"] == 82, f"current_score == 82 (got {ats['current_score']})")
    check(ats["highest_score"] == 82, f"highest_score == 82 (got {ats['highest_score']})")
    check(ats["lowest_score"] == 60, f"lowest_score == 60 (got {ats['lowest_score']})")
    check(ats["average_score"] == 70.7, f"average_score == 70.7 (got {ats['average_score']})")
    check(ats["total_analyses"] == 3, f"total_analyses == 3 (got {ats['total_analyses']})")
    check(ats["score_trend"] == 12, f"score_trend == +12 (got {ats['score_trend']})")
    check([h["score"] for h in ats["history"]] == [60, 70, 82], "history is chronological")
    dist = {d["label"]: d["value"] for d in ats["distribution"]}
    check(dist["80-89"] == 1 and dist["70-79"] == 1 and dist["60-69"] == 1,
          f"score distribution buckets (got {dist})")
    check(sum(dist.values()) == 3, "distribution totals all analyses")

    print("\n[JD Match Analytics]")
    jobs = data["jobs"]
    check(jobs["total_analyzed"] == 2, f"total_analyzed == 2 (got {jobs['total_analyzed']})")
    check(jobs["has_data"] is True, "jobs has_data")
    check(0 <= jobs["average_score"] <= 100, f"average_score in range (got {jobs['average_score']})")
    check(jobs["highest_score"] >= jobs["lowest_score"], "highest >= lowest")
    check(sum(d["value"] for d in jobs["distribution"]) == 2, "match distribution totals JDs")
    check(len(jobs["company_scores"]) == 2, f"company-wise scores (got {len(jobs['company_scores'])})")
    check(jobs["recommended_jobs"] + jobs["not_recommended_jobs"] <= 2, "recommended counts bounded")

    print("\n[Application Analytics]")
    apps = data["applications"]
    check(apps["total"] == 10, f"total == 10 (got {apps['total']})")
    check(apps["applied"] == 1, f"applied == 1 (got {apps['applied']})")
    check(apps["waiting"] == 2, f"waiting == 2 (got {apps['waiting']})")
    check(apps["assessments"] == 1, f"assessments == 1 (got {apps['assessments']})")
    check(apps["interviews"] == 2, f"interviews == 2 (got {apps['interviews']})")
    check(apps["offers"] == 1, f"offers == 1 (got {apps['offers']})")
    check(apps["selected"] == 1, f"selected == 1 (got {apps['selected']})")
    check(apps["rejected"] == 1, f"rejected == 1 (got {apps['rejected']})")
    check(apps["withdrawn"] == 1, f"withdrawn == 1 (got {apps['withdrawn']})")
    # responded = interviews(2) + offer(1) + selected(1) + rejected(1) + assessment(1) = 6
    check(apps["response_rate"] == 60.0, f"response_rate == 60.0 (got {apps['response_rate']})")
    check(apps["interview_rate"] == 20.0, f"interview_rate == 20.0 (got {apps['interview_rate']})")
    check(apps["offer_rate"] == 10.0, f"offer_rate == 10.0 (got {apps['offer_rate']})")
    check(apps["selection_rate"] == 10.0, f"selection_rate == 10.0 (got {apps['selection_rate']})")
    check(sum(d["value"] for d in apps["status_distribution"]) == 10, "status distribution totals apps")
    check(sum(m["value"] for m in apps["monthly"]) == 10, "monthly buckets total apps")
    check(len(apps["funnel"]) == 6, "interview progress funnel has 6 stages")

    print("\n[Cold Email Analytics]")
    emails = data["emails"]
    check(emails["total_contacts"] == 4, f"total_contacts == 4 (got {emails['total_contacts']})")
    check(emails["emails_sent"] == 2, f"emails_sent == 2 (got {emails['emails_sent']})")
    check(emails["emails_failed"] == 1, f"emails_failed == 1 (got {emails['emails_failed']})")
    check(emails["pending_emails"] == 1, f"pending_emails == 1 (got {emails['pending_emails']})")
    check(emails["retry_count"] == 1, f"retry_count == 1 (got {emails['retry_count']})")
    check(emails["success_rate"] == 66.7, f"success_rate == 66.7 (got {emails['success_rate']})")
    check(emails["failure_rate"] == 33.3, f"failure_rate == 33.3 (got {emails['failure_rate']})")
    check(sum(d["value"] for d in emails["daily_sent"]) == 2, "daily_sent totals sent emails")

    print("\n[Overall Performance]")
    perf = data["performance"]
    check(perf["has_data"] is True, "performance has_data")
    check(perf["health_score"] is not None, "health_score computed")
    check(0 <= perf["health_score"] <= 100, f"health_score in range (got {perf['health_score']})")
    check(perf["totals"]["applications"] == 10, "performance totals applications")
    check(perf["rates"]["response_rate"] == 60.0, "performance echoes response rate")

    print("\n[Trends — period switching]")
    for period in ("daily", "weekly", "monthly", "yearly"):
        tr = client.get("/api/analytics/trends", params={"period": period}).json()["trends"]
        check(tr["period"] == period, f"period '{period}' honoured")
        check(sum(p["value"] for p in tr["applications"]) == 10,
              f"'{period}' application buckets total 10")
    monthly = client.get("/api/analytics/trends", params={"period": "monthly"}).json()["trends"]
    check(len(monthly["ats_scores"]) >= 1, "ats trend bucketed")
    check(sum(p["value"] for p in monthly["emails_sent"]) == 2, "email trend totals sent")
    bad = client.get("/api/analytics/trends", params={"period": "nonsense"}).json()["trends"]
    check(bad["period"] == "monthly", "invalid period falls back to monthly")

    print("\n[Insights — evidence-based only]")
    ins = client.get("/api/analytics/insights").json()
    ids = {i["id"] for i in ins["insights"]}
    check("ats-up" in ids, "ATS improvement insight raised (trend +12)")
    check("no-insights" not in ids, "real insights present, not the empty fallback")
    check("app-match-interview" in ids, "higher-match/interview insight (evidence supports it)")
    check("ats-strong" not in ids, "no 'strong ATS' claim at 70.7 average")
    rec_ids = {r["id"] for r in ins["recommendations"]}
    check("rec-ats" in rec_ids, "ATS recommendation (average 70.7 < 75)")
    check("rec-retry" in rec_ids, "retry recommendation (1 failed email)")
    check("rec-send" in rec_ids, "outreach recommendation (1 pending contact)")
    check("rec-default" not in rec_ids, "no filler recommendation when real ones exist")

    print("\n[Comparison]")
    comp = data["comparison"]
    check(comp["ats"]["current"] == 82 and comp["ats"]["previous"] == 70, "current vs previous ATS")
    check(comp["ats"]["change"] == 12, f"ATS change == +12 (got {comp['ats']['change']})")
    check(comp["resume"]["current_resume"] == "My Resume", "resume comparison names active resume")
    check("current_month" in comp["applications"], "application growth block")
    check(comp["email"]["current"] is not None, "email campaign comparison")
    check(comp["email"]["current"]["success_rate"] == 100.0, "latest (retry) campaign success rate")

    print("\n[Section endpoints]")
    check(client.get("/api/analytics/ats").json()["section"]["current_score"] == 82, "/ats section")
    check(client.get("/api/analytics/jobs").json()["section"]["total_analyzed"] == 2, "/jobs section")
    check(client.get("/api/analytics/applications").json()["section"]["total"] == 10, "/applications section")
    check(client.get("/api/analytics/emails").json()["section"]["emails_sent"] == 2, "/emails section")

    print("\n[Filters]")
    since = (TODAY - timedelta(days=10)).isoformat()
    r = client.get("/api/analytics/applications", params={"start_date": since}).json()
    check(r["section"]["total"] == 7, f"date range narrows to 7 apps (got {r['section']['total']})")
    check(r["filters"]["active"] is True, "filters echoed back as active")
    r = client.get("/api/analytics/applications", params={"company": "Acme"}).json()
    check(r["section"]["total"] == 2, f"company filter -> 2 apps (got {r['section']['total']})")
    r = client.get("/api/analytics/applications", params={"job_title": "Backend"}).json()
    check(r["section"]["total"] == 3, f"job title filter -> 3 apps (got {r['section']['total']})")
    r = client.get("/api/analytics/applications", params={"status": "Interview"}).json()
    check(r["section"]["total"] == 2, f"status group filter -> 2 apps (got {r['section']['total']})")
    r = client.get("/api/analytics/ats", params={"min_ats": 80}).json()
    check(r["section"]["total_analyses"] == 1, f"min_ats floor -> 1 report (got {r['section']['total_analyses']})")
    r = client.get("/api/analytics/jobs", params={"min_match": 80})
    check(r.status_code == 200 and r.json()["filters"]["min_match"] == 80, "min_match floor applied")
    check(client.get("/api/analytics/jobs", params={"min_match": 101}).status_code == 422,
          "out-of-range min_match rejected by route validation")
    r = client.get("/api/analytics", params={"start_date": "not-a-date"}).json()
    check(r["filters"]["start_date"] is None, "unparseable date degrades to no filter")
    # Filters must update *all* analytics consistently, not just one section.
    full = client.get("/api/analytics", params={"company": "Acme"}).json()
    check(full["applications"]["total"] == 2, "company filter flows through full payload")

    print("\n[Error handling]")
    bad_range = client.get("/api/analytics", params={
        "start_date": TODAY.isoformat(), "end_date": (TODAY - timedelta(days=5)).isoformat(),
    })
    check(bad_range.status_code == 400, f"start after end -> 400 (got {bad_range.status_code})")
    bad_fmt = client.get("/api/analytics/export", params={"format": "docx"})
    check(bad_fmt.status_code == 400, f"unsupported export format -> 400 (got {bad_fmt.status_code})")

    print("\n[Export]")
    csv_resp = client.get("/api/analytics/export", params={"format": "csv"})
    check(csv_resp.status_code == 200, "CSV export 200")
    check("text/csv" in csv_resp.headers["content-type"], "CSV media type")
    check("attachment" in csv_resp.headers["content-disposition"], "CSV is a download")
    body = csv_resp.content.decode("utf-8-sig")
    check("Section,Metric,Value" in body, "CSV header row")
    check("Average Score" in body and "70.7" in body, "CSV carries real figures")
    xlsx_resp = client.get("/api/analytics/export", params={"format": "xlsx"})
    check(xlsx_resp.status_code == 200, "XLSX export 200")
    check(xlsx_resp.content[:2] == b"PK", "XLSX is a real workbook")
    pdf_resp = client.get("/api/analytics/export", params={"format": "pdf"})
    check(pdf_resp.status_code == 200, "PDF export 200")
    check(pdf_resp.content[:4] == b"%PDF", "PDF is a real PDF")
    check(len(pdf_resp.content) > 1000, "PDF has content")

    print("\n[Empty state — no data]")
    as_user(other_id)
    empty = client.get("/api/analytics").json()
    check(empty["ats"]["has_data"] is False, "empty ATS section")
    check(empty["ats"]["current_score"] is None, "no ATS score for fresh user")
    check(empty["applications"]["total"] == 0, "no applications")
    check(empty["applications"]["response_rate"] == 0.0, "rates degrade to 0, not divide-by-zero")
    check(empty["performance"]["health_score"] is None, "no health score without data")
    check(empty["performance"]["has_data"] is False, "performance reports no data")
    empty_ids = {i["id"] for i in empty["insights"]}
    check("no-insights" in empty_ids, "empty-data insight fallback")
    check(len(empty_ids) == 1, "no invented insights without data")
    check(client.get("/api/analytics/export", params={"format": "csv"}).status_code == 200,
          "export still works with no data")

    print("\n[Security — per-user isolation]")
    check(empty["ats"]["total_analyses"] == 0, "other user sees no ATS reports")
    check(empty["jobs"]["total_analyzed"] == 0, "other user sees no JD matches")
    check(empty["emails"]["total_contacts"] == 0, "other user sees no contacts")
    check(empty["comparison"]["ats"]["current"] is None, "other user sees no comparison")
    as_user(user_id)
    check(client.get("/api/analytics").json()["applications"]["total"] == 10,
          "original user's analytics intact")

    print(f"\n{'='*50}\n  Passed: {_passed}   Failed: {_failed}\n{'='*50}")
    sys.exit(1 if _failed else 0)


if __name__ == "__main__":
    main()
