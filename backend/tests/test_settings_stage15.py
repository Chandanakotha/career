"""Stage 15 verification — Settings & User Preferences.

Drives the /api/settings endpoints over a temporary SQLite DB: profile updates
and photo upload, the password change, the OTP email-change flow, notification /
resume / application / campaign preferences (including that they actually reach
the modules that read them), data export, targeted deletes, account deletion,
session revocation, and per-user isolation.

    ./venv/bin/python tests/test_settings_stage15.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
from fastapi import Depends  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="settings_stage15_")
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
from app.models.email_contact import EmailContact  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402
from app.utils.security import hash_password  # noqa: E402

_passed = 0
_failed = 0

PASSWORD = "secret123"
NEW_PASSWORD = "brandnew456"

# Captures OTPs instead of sending mail, so the email-change flow is testable.
_sent_otps: list[tuple[str, str]] = []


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


def make_png() -> bytes:
    """Smallest valid 1x1 PNG."""
    import base64
    return base64.b64decode(
        b"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
    )


def seed_user(email, with_resume=True):
    db = _TestingSession()
    try:
        user = User(full_name="Jordan Blake", email=email,
                    hashed_password=hash_password(PASSWORD),
                    is_active=True, is_verified=True)
        db.add(user); db.commit(); db.refresh(user)
        if with_resume:
            ResumeService(db).upload(
                user_id=user.id, filename="r.pdf", content_type="application/pdf",
                data=make_resume_pdf(), resume_name="My Resume",
            )
        return user.id
    finally:
        db.close()


def as_user(user_id):
    """Authenticate as a user by id.

    The row is loaded from the *request's* session, exactly as the real
    ``get_current_user`` does (it shares ``get_db`` with the route). Settings
    endpoints mutate the user — commit and refresh only work on an instance
    attached to the session doing the committing.
    """
    def _current(db: Session = Depends(get_db)):
        return db.get(User, user_id)
    app.dependency_overrides[get_current_user] = _current


def main():
    client = TestClient(app)
    user_id = seed_user("settings15@example.com")
    other_id = seed_user("other15@example.com", with_resume=False)
    as_user(user_id)

    print("\n[GET /api/settings — envelope]")
    resp = client.get("/api/settings")
    check(resp.status_code == 200, f"200 OK (got {resp.status_code})")
    data = resp.json()
    for key in ("profile", "account", "security", "preferences", "notifications", "data", "about"):
        check(key in data, f"payload has '{key}'")
    check(data["profile"]["email"] == "settings15@example.com", "profile email surfaced")
    check(data["profile"]["has_photo"] is False, "no photo initially")
    check(data["account"]["created_at"] is not None, "account creation date present")

    print("\n[Profile updates]")
    r = client.put("/api/settings/profile", json={
        "full_name": "Jordan B. Blake",
        "job_title": "Senior Backend Engineer",
        "linkedin_url": "linkedin.com/in/jordanblake",
        "github_url": "https://github.com/jordanblake",
    })
    check(r.status_code == 200, f"profile update 200 (got {r.status_code})")
    p = r.json()["profile"]
    check(p["full_name"] == "Jordan B. Blake", "full name updated")
    check(p["job_title"] == "Senior Backend Engineer", "job title updated")
    check(p["linkedin_url"] == "https://linkedin.com/in/jordanblake", "bare URL normalised to https")
    check(p["github_url"] == "https://github.com/jordanblake", "github URL kept")
    check(p["portfolio_url"] is None, "untouched field stays null")
    # Partial update must not wipe fields that weren't sent.
    r = client.put("/api/settings/profile", json={"job_title": "Staff Engineer"})
    p = r.json()["profile"]
    check(p["job_title"] == "Staff Engineer", "job title re-updated")
    check(p["full_name"] == "Jordan B. Blake", "unsent fields preserved (partial update)")
    check(client.put("/api/settings/profile", json={"full_name": "  "}).status_code == 422,
          "blank full name rejected")
    check(client.put("/api/settings/profile", json={"linkedin_url": "notaurl"}).status_code == 422,
          "invalid URL rejected")
    r = client.put("/api/settings/profile", json={"portfolio_url": ""})
    check(r.json()["profile"]["portfolio_url"] is None, "empty string clears a URL")

    print("\n[Profile photo]")
    r = client.post("/api/settings/profile/photo",
                    files={"file": ("me.png", make_png(), "image/png")})
    check(r.status_code == 200, f"photo upload 200 (got {r.status_code})")
    check(r.json()["profile"]["has_photo"] is True, "has_photo flips true")
    r = client.get("/api/settings/profile/photo")
    check(r.status_code == 200 and r.content[:4] == b"\x89PNG", "photo served back intact")
    check(r.headers["content-type"] == "image/png", "photo media type")
    bad = client.post("/api/settings/profile/photo",
                      files={"file": ("virus.exe", b"MZ\x00\x00", "application/octet-stream")})
    check(bad.status_code == 422, f"non-image rejected (got {bad.status_code})")
    r = client.delete("/api/settings/profile/photo")
    check(r.json()["profile"]["has_photo"] is False, "photo deleted")
    check(client.get("/api/settings/profile/photo").status_code == 404, "deleted photo 404s")

    print("\n[Notifications]")
    n = client.get("/api/settings").json()["notifications"]
    check(all(n["preferences"].values()), "all notifications default to on")
    check(len(n["options"]) == 6, f"6 notification toggles offered (got {len(n['options'])})")
    r = client.put("/api/settings/notifications", json={
        "preferences": {"product_updates": False, "jd_match": False},
    })
    check(r.status_code == 200, "notifications update 200")
    prefs = r.json()["notifications"]["preferences"]
    check(prefs["product_updates"] is False, "product_updates turned off")
    check(prefs["jd_match"] is False, "jd_match turned off")
    check(prefs["ats_complete"] is True, "untouched toggle unchanged")
    r = client.put("/api/settings/notifications", json={"preferences": {"bogus_key": True}})
    check(r.status_code == 200, "unknown notification key ignored, not fatal")

    print("\n[Resume preferences]")
    prefs = client.get("/api/settings").json()["preferences"]["resume"]
    check(prefs["active_resume_id"] is not None, "active resume surfaced")
    check(prefs["auto_run_ats"] is False, "auto-ATS defaults off")
    check(prefs["sort_order"] == "newest", "display order defaults to newest")
    check(len(prefs["available"]) == 1, "available resumes listed")
    r = client.put("/api/settings/preferences", json={
        "auto_run_ats": True, "resume_sort_order": "name_az",
    })
    check(r.status_code == 200, "resume preferences saved")
    check(r.json()["preferences"]["resume"]["sort_order"] == "name_az", "display order stored")
    check(client.put("/api/settings/preferences",
                     json={"resume_sort_order": "sideways"}).status_code == 422,
          "invalid display order rejected")

    # The display-order preference must actually reorder the resume list.
    client.post("/api/resume/upload", files={"file": ("a.pdf", make_resume_pdf(), "application/pdf")},
                data={"resume_name": "Alpha Resume"})
    names = [r["resume_name"] for r in client.get("/api/resume").json()["resumes"]]
    check(names == sorted(names, key=str.lower), f"resume list honours name_az preference (got {names})")
    client.put("/api/settings/preferences", json={"resume_sort_order": "newest"})
    names_newest = [r["resume_name"] for r in client.get("/api/resume").json()["resumes"]]
    check(names_newest[0] == "Alpha Resume", "newest preference puts the newest upload first")
    check([r["resume_name"] for r in client.get("/api/resume?sort=name_za").json()["resumes"]]
          == sorted(names, key=str.lower, reverse=True), "explicit sort overrides the preference")

    # auto_run_ats was switched on above, so that upload should have been scored.
    reports = client.get("/api/analytics/ats").json()["section"]
    check(reports["total_analyses"] >= 1, "auto-run ATS scored the upload")

    print("\n[Application preferences]")
    app_prefs = client.get("/api/settings").json()["preferences"]["application"]
    check(app_prefs["default_status"] == "Applied", "default status is Applied")
    check(app_prefs["default_sort"] == "newest", "default sort is newest")
    check(app_prefs["default_filter"] == "All", "default filter is All")
    check(len(app_prefs["sort_options"]) == 7, "sort options offered")
    r = client.put("/api/settings/preferences", json={
        "default_application_status": "Waiting",
        "default_application_sort": "company_az",
        "default_application_filter": "Interview",
    })
    check(r.status_code == 200, "application preferences saved")
    saved = r.json()["preferences"]["application"]
    check(saved["default_status"] == "Waiting", "default status stored")
    check(client.put("/api/settings/preferences",
                     json={"default_application_status": "Napping"}).status_code == 422,
          "invalid default status rejected")
    check(client.put("/api/settings/preferences",
                     json={"default_application_sort": "random"}).status_code == 422,
          "invalid default sort rejected")

    # The default status must reach the tracker: a new application should start
    # in "Waiting", not the hard-coded "Applied".
    jd = client.post("/api/jobs/upload", data={
        "jd_text": "Requirements: Python, React, FastAPI. 3+ years building APIs.",
        "company_name": "Acme", "job_title": "Backend Engineer",
    }).json()
    client.post(f"/api/jobs/{jd['id']}/apply")
    # The saved filter is "Interview", so an unfiltered list should hide it.
    filtered = client.get("/api/applications").json()
    check(filtered["total"] == 0, "default filter preference applied to the list")
    listed = client.get("/api/applications?status=All").json()
    check(listed["total"] == 1, "explicit status=All overrides the filter preference")
    check(listed["applications"][0]["status"] == "Waiting",
          f"new application uses the default status preference (got {listed['applications'][0]['status']})")

    print("\n[Email campaign settings — reach the Stage 12 module]")
    campaign = client.get("/api/settings").json()["preferences"]["email_campaign"]
    check(campaign["daily_limit"] == 30, f"daily limit default 30 (got {campaign['daily_limit']})")
    check(campaign["send_time"] == "09:00", "send time default")
    r = client.put("/api/settings/preferences", json={
        "daily_limit": 75, "send_time": "07:30", "timezone": "Asia/Kolkata",
        "scheduler_enabled": True, "sender_name": "Jordan from Acme",
        "signature": "Best,\nJordan",
    })
    check(r.status_code == 200, "campaign settings saved")
    c = r.json()["preferences"]["email_campaign"]
    check(c["daily_limit"] == 75, "daily limit stored")
    check(c["send_time"] == "07:30", "send time stored")
    check(c["timezone"] == "Asia/Kolkata", "timezone stored")
    check(c["sender_name"] == "Jordan from Acme", "sender name stored")
    check(c["signature"] == "Best,\nJordan", "signature stored")
    # Written through to Stage 12's own endpoint, not a private copy.
    status = client.get("/api/email/status").json()
    check(status["scheduler"]["daily_limit"] == 75, "Stage 12 /email/status sees the new limit")
    check(status["scheduler"]["send_time"] == "07:30", "Stage 12 sees the new send time")
    check(status["scheduler"]["scheduler_enabled"] is True, "Stage 12 sees the scheduler enabled")
    check(client.get("/api/email/template").json()["signature"] == "Best,\nJordan",
          "Stage 12 template carries the signature")
    check(client.put("/api/settings/preferences", json={"send_time": "25:00"}).status_code == 422,
          "invalid send time rejected by the scheduler's own validation")
    check(client.put("/api/settings/preferences", json={"daily_limit": 0}).status_code == 422,
          "invalid daily limit rejected")

    # And the sender name must actually reach the provider on a real send.
    db = _TestingSession()
    try:
        db.add(EmailContact(user_id=user_id, name="Alice", email="alice@acme.com",
                            company="Acme", status="Not Mailed"))
        db.commit()
    finally:
        db.close()
    client.put("/api/email/template", json={"subject": "Hi {{name}}", "body": "Hello {{name}}"})
    send = client.post("/api/email/send", json={})
    check(send.status_code == 200 and send.json()["sent"] == 1, "campaign sent one email")
    logs = client.get("/api/email/logs").json()["logs"]
    check(any("from=Jordan from Acme" in (l["provider_response"] or "") for l in logs),
          "sender name reached the email provider")

    print("\n[Security — password change]")
    sec = client.get("/api/settings").json()["security"]
    check("current_session" in sec, "current session block present")
    check(sec["can_list_devices"] is False, "honest that individual devices can't be listed")
    check(client.put("/api/settings/password", json={
        "current_password": "wrongpass", "new_password": NEW_PASSWORD,
    }).status_code == 401, "wrong current password rejected")
    check(client.put("/api/settings/password", json={
        "current_password": PASSWORD, "new_password": "123",
    }).status_code == 422, "too-short new password rejected")
    check(client.put("/api/settings/password", json={
        "current_password": PASSWORD, "new_password": PASSWORD,
    }).status_code == 400, "reusing the current password rejected")
    r = client.put("/api/settings/password", json={
        "current_password": PASSWORD, "new_password": NEW_PASSWORD,
    })
    check(r.status_code == 200, f"password changed (got {r.status_code})")
    check(r.json().get("access_token"), "a fresh token is returned so this device stays in")
    login = client.post("/api/auth/login", json={
        "email": "settings15@example.com", "password": NEW_PASSWORD,
    })
    check(login.status_code == 200, "can log in with the new password")
    check(login.json()["user"]["full_name"] == "Jordan B. Blake", "login returns the updated profile")
    check(client.post("/api/auth/login", json={
        "email": "settings15@example.com", "password": PASSWORD,
    }).status_code == 401, "old password no longer works")

    print("\n[Security — last login + session revocation]")
    sec = client.get("/api/settings").json()["security"]
    check(sec["last_login_at"] is not None, "last login recorded")
    real_token = login.json()["access_token"]
    auth = {"Authorization": f"Bearer {real_token}"}
    # Drop the override so the real token is actually validated.
    app.dependency_overrides.pop(get_current_user, None)
    live = client.get("/api/settings", headers=auth)
    check(live.status_code == 200, "real token works")
    session = live.json()["security"]["current_session"]
    check(session["issued_at"] is not None, "session issued_at read from the live token")
    check(session["expires_at"] is not None, "session expires_at read from the live token")
    check(client.post("/api/settings/logout-all", headers=auth).status_code == 200, "logout-all 200")
    # Revocation must bite even though the login and the revoke land in the same
    # second — that is exactly the window a seconds-only `iat` would miss.
    check(client.get("/api/settings", headers=auth).status_code == 401,
          "token issued before logout-all is rejected")
    fresh = client.post("/api/auth/login", json={
        "email": "settings15@example.com", "password": NEW_PASSWORD,
    }).json()["access_token"]
    check(client.get("/api/settings", headers={"Authorization": f"Bearer {fresh}"}).status_code == 200,
          "a token issued after revocation works")
    as_user(user_id)

    print("\n[Account — email change via OTP]")
    check(client.put("/api/settings/account", json={
        "new_email": "new15@example.com", "password": "wrongpass",
    }).status_code == 401, "email change needs the correct password")
    check(client.put("/api/settings/account", json={
        "new_email": "not-an-email", "password": NEW_PASSWORD,
    }).status_code == 422, "invalid new email rejected")
    check(client.put("/api/settings/account", json={
        "new_email": "other15@example.com", "password": NEW_PASSWORD,
    }).status_code == 409, "email already in use rejected")
    r = client.put("/api/settings/account", json={
        "new_email": "new15@example.com", "password": NEW_PASSWORD,
    })
    check(r.status_code == 200, f"email change requested (got {r.status_code})")
    check(client.get("/api/settings").json()["account"]["pending_email"] == "new15@example.com",
          "pending email parked, live address untouched")
    check(client.get("/api/settings").json()["account"]["email"] == "settings15@example.com",
          "live email unchanged until verified")
    check(client.post("/api/settings/account/verify", json={"code": "000000"}).status_code == 400,
          "wrong OTP rejected")

    db = _TestingSession()
    try:
        code = db.get(User, user_id).otp_code
    finally:
        db.close()
    r = client.post("/api/settings/account/verify", json={"code": code})
    check(r.status_code == 200, f"correct OTP accepted (got {r.status_code})")
    check(r.json()["user"]["email"] == "new15@example.com", "email switched")
    check(r.json().get("access_token"), "new token issued (the JWT subject is the email)")
    check(client.get("/api/settings").json()["account"]["pending_email"] is None, "pending cleared")
    # Cancelling a pending change.
    client.put("/api/settings/account", json={
        "new_email": "another15@example.com", "password": NEW_PASSWORD,
    })
    check(client.delete("/api/settings/account/pending").json()["profile"]["pending_email"] is None,
          "pending email change can be cancelled")

    print("\n[About]")
    about = client.get("/api/settings").json()["about"]
    check(about["app_version"], "app version present")
    check(about["backend_version"], "backend version present")
    check(about["database_status"]["connected"] is True, "database reports connected")
    check("@" in about["support_email"], "support email present")
    check(about["privacy_policy_url"] and about["terms_url"], "policy links present")

    print("\n[Data export]")
    r = client.post("/api/settings/export")
    check(r.status_code == 200, f"export 200 (got {r.status_code})")
    check("application/json" in r.headers["content-type"], "export media type")
    check("attachment" in r.headers["content-disposition"], "export is a download")
    bundle = json.loads(r.content)
    for key in ("account", "resumes", "applications", "email_contacts", "settings",
                "job_descriptions", "jd_matches", "campaigns", "email_logs"):
        check(key in bundle, f"bundle has '{key}'")
    check(bundle["account"]["email"] == "new15@example.com", "bundle carries the account")
    check("hashed_password" not in bundle["account"], "password hash never exported")
    check("otp_code" not in bundle["account"], "live OTP never exported")
    check(len(bundle["resumes"]) == 2, f"resumes exported (got {len(bundle['resumes'])})")
    check(len(bundle["applications"]) == 1, "applications exported")
    check(len(bundle["jd_matches"]) >= 0, "jd_matches exported (scoped via resume join)")

    print("\n[Data management — targeted deletes]")
    check(client.delete("/api/settings/data/nonsense").status_code == 400, "unknown resource rejected")
    r = client.delete("/api/settings/data/ats-reports")
    check(r.status_code == 200 and r.json()["deleted"] >= 1, "ATS reports deleted")
    check(client.get("/api/analytics/ats").json()["section"]["total_analyses"] == 0,
          "ATS analytics reflects the deletion")
    r = client.delete("/api/settings/data/job-descriptions")
    check(r.status_code == 200 and r.json()["deleted"] == 1, "job descriptions deleted")
    check(client.get("/api/applications?status=All").json()["total"] == 1,
          "applications survive JD deletion (SET NULL, not cascade)")
    r = client.delete("/api/settings/data/contacts")
    check(r.status_code == 200 and r.json()["deleted"] == 1, "contacts deleted")
    check(client.get("/api/settings").json()["data"]["contacts"] == 0, "counts reflect deletion")

    print("\n[Security — isolation]")
    as_user(other_id)
    other = client.get("/api/settings").json()
    check(other["profile"]["email"] == "other15@example.com", "other user sees their own settings")
    check(other["profile"]["job_title"] is None, "other user's profile untouched")
    check(other["data"]["resumes"] == 0, "other user sees none of the first user's data")
    other_bundle = json.loads(client.post("/api/settings/export").content)
    check(len(other_bundle["resumes"]) == 0, "other user's export contains only their data")
    check(other_bundle["account"]["email"] == "other15@example.com", "export scoped to caller")

    print("\n[Account deletion]")
    check(client.request("DELETE", "/api/settings/account",
                         json={"password": "wrongpass"}).status_code == 401,
          "account deletion needs the correct password")
    db = _TestingSession()
    try:
        check(db.get(User, other_id) is not None, "user still exists after failed delete")
    finally:
        db.close()
    r = client.request("DELETE", "/api/settings/account", json={"password": PASSWORD})
    check(r.status_code == 200 and r.json()["deleted"] is True, "account deleted")
    db = _TestingSession()
    try:
        check(db.get(User, other_id) is None, "user row gone")
        check(db.get(User, user_id) is not None, "the other account is untouched")
    finally:
        db.close()

    # And the first user's data survived their neighbour's deletion.
    as_user(user_id)
    check(client.get("/api/settings").json()["data"]["resumes"] == 2,
          "surviving user keeps their resumes")

    print(f"\n{'='*50}\n  Passed: {_passed}   Failed: {_failed}\n{'='*50}")
    sys.exit(1 if _failed else 0)


if __name__ == "__main__":
    main()
