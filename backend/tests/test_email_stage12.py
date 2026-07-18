"""Stage 12 verification — Cold Email Campaign.

Full API over a temporary SQLite DB using the deterministic DevEmailProvider
(addresses starting with 'fail' or on 'invalid.test' fail on purpose). Covers
template save, placeholder replacement, send-now, daily limit, status updates,
pause/resume/stop, retry, clear marks, scheduler (one-run-per-day), history, logs,
provider abstraction and security.

    ./venv/bin/python tests/test_email_stage12.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="email_stage12_")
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

from starlette.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.api.dependencies import get_db, get_current_user  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.email_contact import EmailContact  # noqa: E402
from app.services.providers.email_provider import DevEmailProvider, set_email_provider  # noqa: E402
from app.services.scheduler_service import SchedulerService  # noqa: E402
from app.services.email_template_service import EmailTemplateService  # noqa: E402

# Force the deterministic dev provider.
set_email_provider(DevEmailProvider())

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


def seed(email):
    db = _TestingSession()
    try:
        u = User(full_name="U", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(u); db.commit(); db.refresh(u)
        return u.id
    finally:
        db.close()


def as_user(user_id):
    db = _TestingSession()
    try:
        u = db.get(User, user_id)
    finally:
        db.close()
    app.dependency_overrides[get_current_user] = lambda: u


def add_contacts(user_id, specs):
    """specs: list of (name, email, company, job_title)."""
    db = _TestingSession()
    try:
        for name, email, company, title in specs:
            db.add(EmailContact(user_id=user_id, name=name, email=email, company=company,
                                job_title=title, status="Not Mailed"))
        db.commit()
    finally:
        db.close()


def test_units():
    print("\n[Template placeholder replacement — unit]")
    db = _TestingSession()
    try:
        uid = seed("tpl@example.com")
        svc = EmailTemplateService(db)
        svc.save(uid, "Hi {{name}} at {{company}}", "You're a {{job_title}}. Unknown: {{foo}}.", "— Me")
        tpl = svc.get(uid)

        class C:
            name = "Alex"; company = "Acme"; job_title = "Recruiter"
        subject, html = svc.render(tpl, C())
        check(subject == "Hi Alex at Acme", f"subject placeholders replaced ({subject})")
        check("You're a Recruiter" in html, "body placeholders replaced")
        check("Unknown: ." in html, "unknown placeholder left blank")
        check("— Me" in html, "signature appended")

        class Blank:
            name = "Sam"; company = ""; job_title = ""
        s2, _ = svc.render(tpl, Blank())
        check(s2 == "Hi Sam at ", "missing company renders blank (not guessed)")
    finally:
        db.close()


def test_api():
    client = TestClient(app)
    user_id = seed("owner12@example.com")
    other_id = seed("intruder12@example.com")
    as_user(user_id)

    print("\n[Template save + validation]")
    check(client.get("/api/email/template").json()["exists"] is False, "no template initially")
    no_tpl_send = client.post("/api/email/send")
    check(no_tpl_send.status_code == 422, "send without template -> 422")
    bad = client.put("/api/email/template", json={"subject": "", "body": "x"})
    check(bad.status_code == 422, "empty subject rejected")
    tpl = client.put("/api/email/template", json={"subject": "Hello {{name}}", "body": "Hi {{name}} at {{company}}.", "signature": "Best"})
    check(tpl.status_code == 200 and tpl.json()["exists"], "template saved")
    check(client.get("/api/email/template").json()["subject"] == "Hello {{name}}", "template persists")
    check(set(client.get("/api/email/template").json()["variables"]) == {"name", "company", "job_title"}, "supported variables reported")

    print("\n[Preview]")
    pv = client.get("/api/email/template/preview").json()
    check("{{" not in pv["subject"], "preview has placeholders resolved")

    print("\n[Scheduler config]")
    sch = client.post("/api/email/schedule", json={"scheduler_enabled": True, "send_time": "09:30", "timezone": "UTC", "daily_limit": 3})
    check(sch.status_code == 200 and sch.json()["daily_limit"] == 3, "scheduler config saved")
    badtime = client.post("/api/email/schedule", json={"send_time": "99:99"})
    check(badtime.status_code == 422, "invalid send time rejected")

    print("\n[Send Now — daily limit + status updates]")
    add_contacts(user_id, [
        ("A", "a@x.com", "Acme", "Recruiter"),
        ("B", "b@x.com", "Beta", "HR"),
        ("C", "c@x.com", "Gamma", "Lead"),
        ("D", "d@x.com", "Delta", "Manager"),
        ("E", "fail-e@x.com", "Epsilon", "Recruiter"),  # will fail
    ])
    send = client.post("/api/email/send").json()
    check(send["queued"] == 3, f"daily limit caps batch to 3 (queued={send['queued']})")
    check(send["sent"] == 3 and send["failed"] == 0, "first 3 contacts sent")
    prog = client.get("/api/email/status").json()["progress"]
    check(prog["sent"] == 3 and prog["pending"] == 2, "status reflects sent/pending")
    check(prog["remaining_today"] == 0, "remaining today is 0 after hitting limit")

    print("\n[Daily limit blocks further sends same day]")
    send2 = client.post("/api/email/send").json()
    check(send2["sent"] == 0 and send2["campaign_id"] is None, "no more sends once daily limit reached")

    print("\n[Raise limit -> remaining contacts incl. failure]")
    client.post("/api/email/schedule", json={"daily_limit": 30})
    send3 = client.post("/api/email/send").json()
    check(send3["queued"] == 2, "remaining 2 contacts queued")
    check(send3["sent"] == 1 and send3["failed"] == 1, "1 sent, 1 failed (fail-e)")

    print("\n[Status updates + failure reason logged]")
    db = _TestingSession()
    try:
        failed_contact = db.query(EmailContact).filter(EmailContact.email == "fail-e@x.com").first()
        mailed = db.query(EmailContact).filter(EmailContact.status == "Mailed").count()
    finally:
        db.close()
    check(failed_contact.status == "Failed", "failed contact marked Failed")
    check(mailed == 4, "4 contacts Mailed")
    logs = client.get("/api/email/logs").json()
    check(logs["total"] == 5, f"5 email logs recorded — one per contact (got {logs['total']})")
    failed_logs = client.get("/api/email/logs?status=failed").json()
    check(failed_logs["total"] == 1 and failed_logs["logs"][0]["failure_reason"], "failure reason stored in log")
    check(any(l["provider_response"] for l in logs["logs"] if l["status"] == "sent"), "provider response stored on success")

    print("\n[Campaign history]")
    hist = client.get("/api/email/history").json()
    check(hist["total"] == 2, f"2 campaigns in history (got {hist['total']})")
    check(all(c["duration_seconds"] is not None for c in hist["campaigns"]), "campaigns record duration")
    check(hist["campaigns"][0]["sent"] >= 1, "history stores sent counts")

    print("\n[Retry failed]")
    # Change the failing address to a good one, then retry.
    db = _TestingSession()
    try:
        fc = db.query(EmailContact).filter(EmailContact.email == "fail-e@x.com").first()
        fc.email = "good-e@x.com"
        db.commit()
    finally:
        db.close()
    retry = client.post("/api/email/retry", json={"mode": "all"}).json()
    check(retry["queued"] == 1 and retry["sent"] == 1, "retry all failed re-sends and succeeds")
    check(client.get("/api/email/status").json()["progress"]["failed"] == 0, "no failed contacts after successful retry")

    print("\n[Pause / Resume / Stop]")
    pause = client.post("/api/email/pause").json()
    check(pause["paused"] is True, "pause sets paused flag")
    check(client.post("/api/email/send").status_code == 409, "cannot send while paused")
    resume = client.post("/api/email/resume").json()
    check(resume["paused"] is False, "resume clears paused flag")
    stop = client.post("/api/email/stop").json()
    check(stop["stopped"] is True, "stop returns stopped")

    print("\n[Clear all marks]")
    clr = client.post("/api/email/clear").json()
    check(clr["reset"] == 5, f"clear resets all 5 contacts (got {clr['reset']})")
    check(client.get("/api/email/status").json()["progress"]["pending"] == 5, "all contacts Not Mailed after clear")

    print("\n[Scheduler one-run-per-day]")
    # Enable scheduler and trigger via the service at a due time.
    client.post("/api/email/schedule", json={"scheduler_enabled": True, "send_time": "08:00", "daily_limit": 2})
    db = _TestingSession()
    try:
        sched = SchedulerService(db)
        due_now = datetime(2026, 7, 13, 9, 0, 0)  # after 08:00
        r1 = sched.run_if_due(user_id, now=due_now)
        r2 = sched.run_if_due(user_id, now=due_now)  # same day -> should NOT run again
    finally:
        db.close()
    check(r1["ran"] is True and r1["sent"] == 2, "scheduled run sends up to daily limit")
    check(r2["ran"] is False, "second run same day is blocked (one run/day)")

    print("\n[Provider abstraction]")
    check(client.get("/api/email/status").json()["provider"] == "dev", "status reports the active provider")

    print("\n[Security — ownership]")
    as_user(other_id)
    check(client.get("/api/email/template").json()["exists"] is False, "other user has no template")
    check(client.get("/api/email/history").json()["total"] == 0, "other user sees no campaigns")
    check(client.get("/api/email/logs").json()["total"] == 0, "other user sees no logs")
    check(client.post("/api/email/send").status_code == 422, "other user cannot send (no template)")


if __name__ == "__main__":
    test_units()
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
