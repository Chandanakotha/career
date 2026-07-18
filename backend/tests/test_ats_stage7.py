"""Stage 7 verification — ATS scoring, report generation, history & PDF export.

Covers the pure scoring service (unit) and the full HTTP scoring API over a
temporary SQLite DB (integration). Run with the project venv:

    ./venv/bin/python tests/test_ats_stage7.py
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

_tmp = tempfile.mkdtemp(prefix="ats_stage7_")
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
from app.models.resume import Resume  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402
from app.services.ats_score_service import ATSScoreService, grade_for_score, SCORING_CONFIG  # noqa: E402
from app.utils.ats_pdf import build_report_pdf  # noqa: E402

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


# ---------------------------------------------------------------------------
# Unit — pure scoring service
# ---------------------------------------------------------------------------

def compat(checks, **extra):
    """Build a minimal compatibility report for the scorer."""
    base = {"summary": {}, "extracted": {}, "group_order": [], "checks": checks}
    base.update(extra)
    return base


def mk(id, status, group="G", title=None, **rec):
    return {
        "id": id, "group": group, "title": title or id, "status": status,
        "detail": f"{id}:{status}",
        "issue": rec.get("issue"), "reason": rec.get("reason"), "fix": rec.get("fix"),
    }


def test_scoring_unit():
    print("\n[Scoring service — unit]")
    scorer = ATSScoreService()

    # Weights sum to 100 by construction.
    check(sum(SCORING_CONFIG.values()) == 100, f"weights sum to 100 ({sum(SCORING_CONFIG.values())})")

    # All-passing checks -> perfect score.
    all_pass = [
        mk("file_format", "passed"),
        mk("text_extractable", "passed"), mk("text_image_only", "passed"),
        mk("contact_name", "passed"), mk("contact_email", "passed"), mk("contact_phone", "passed"),
        mk("section_experience", "passed"), mk("section_education", "passed"), mk("section_skills", "passed"),
        mk("layout_columns", "passed"), mk("layout_fonts", "passed"),
        mk("content_dates", "passed"), mk("content_bullets", "passed"),
        mk("text_encoding", "passed"), mk("special_characters", "passed"),
        mk("hyperlink_format", "passed"),
    ]
    r = scorer.score(compat(all_pass))
    check(r["score"] == 100, f"all-passing -> 100 (got {r['score']})")
    check(r["grade"] == "Excellent" and r["grade_color"] == "green", "grade Excellent/green at 100")
    check(len(r["strengths"]) == len(all_pass), "every passed check becomes a strength")
    check(r["recommendations"] == [], "no recommendations when all pass")

    # Information checks never affect the score.
    with_info = all_pass + [mk("meta_pages", "information")]
    check(scorer.score(compat(with_info))["score"] == 100, "information checks excluded from score")

    # A failed critical check surfaces as a critical issue + drops the score.
    failing = [
        mk("text_image_only", "failed", issue="image only", reason="r", fix="f"),
        mk("text_extractable", "failed", issue="no text", reason="r", fix="f"),
        mk("contact_email", "failed", issue="no email", reason="r", fix="f"),
        mk("section_experience", "warning", issue="missing", reason="r", fix="f"),
    ]
    rf = scorer.score(compat(failing))
    crit_ids = {c["id"] for c in rf["critical_issues"]}
    check({"text_image_only", "text_extractable", "contact_email"} <= crit_ids, "critical issues detected")
    check(rf["score"] < 60 and rf["grade"] == "Poor" and rf["grade_color"] == "red", f"low score -> Poor/red ({rf['score']})")
    check(all(rec.get("fix") for rec in rf["recommendations"]), "recommendations carry a fix")

    # Category breakdown: earned <= weight and percentage in range.
    br = rf["breakdown"]
    check(all(0 <= b["earned"] <= b["weight"] for b in br), "earned within [0, weight] per category")
    check(all(0 <= b["percentage"] <= 100 for b in br), "percentage within [0,100]")

    # Score always within [0,100] for mixed input.
    mixed = [mk("section_experience", "warning"), mk("layout_columns", "failed"), mk("contact_email", "passed")]
    sc = scorer.score(compat(mixed))["score"]
    check(0 <= sc <= 100, f"mixed score within bounds ({sc})")

    # Grade bands.
    bands = [(95, "Excellent"), (85, "Very Good"), (75, "Good"), (65, "Needs Improvement"), (40, "Poor")]
    ok = all(grade_for_score(s)[0] == g for s, g in bands)
    check(ok, "grade bands map correctly")

    # Unscorable (encrypted/corrupted) -> 0 with one critical issue.
    u = scorer.unscorable("The PDF is password-protected.")
    check(u["score"] == 0 and len(u["critical_issues"]) == 1, "unscorable -> score 0 + critical issue")


def test_pdf_unit():
    print("\n[PDF export — unit]")
    scorer = ATSScoreService()
    report = scorer.score(compat([mk("contact_email", "passed"), mk("layout_columns", "warning", issue="i", reason="r", fix="f")]))
    report.update({"resume_name": "Test", "file_name": "t.pdf", "generated_at": "2026-07-12T10:00:00"})
    pdf = build_report_pdf(report)
    check(pdf.startswith(b"%PDF"), "PDF export produces a valid PDF")
    doc = fitz.open(stream=pdf, filetype="pdf")
    text = "".join(p.get_text() for p in doc)
    check("ATS Compatibility Report" in text, "PDF contains report title")
    check("Overall ATS Score" in text, "PDF contains the score")
    doc.close()


# ---------------------------------------------------------------------------
# Integration — HTTP API over SQLite
# ---------------------------------------------------------------------------

def override_get_db():
    db = _TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


def make_pdf_bytes(tag="Alex Johnson"):
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        tag, "alex.johnson@example.com | (206) 555-0111",
        "linkedin.com/in/alexjohnson | github.com/alexj",
        "PROFESSIONAL SUMMARY", "Engineer with strong background.",
        "EXPERIENCE", "Senior Engineer at Globex, Jan 2020 to May 2024",
        "EDUCATION", "B.S. Computer Science, 2015 to 2019",
        "SKILLS", "Python, React, FastAPI, PostgreSQL",
        "PROJECTS", "Built an open-source tool.",
    ]
    y = 60
    for ln in lines:
        page.insert_text((60, y), ln, fontsize=12)
        y += 22
    return doc.tobytes()


def seed(email):
    db = _TestingSession()
    try:
        user = User(full_name="T", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        resume = ResumeService(db).upload(
            user_id=user.id, filename="alex.pdf", content_type="application/pdf",
            data=make_pdf_bytes(), resume_name="Alex Resume",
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


def test_api():
    print("\n[HTTP API — POST /api/ats/score]")
    client = TestClient(app)
    user_id, resume_id = seed("owner7@example.com")
    other_id, _ = seed("intruder7@example.com")

    as_user(user_id)
    r = client.post("/api/ats/score", json={"resume_id": resume_id})
    check(r.status_code == 200, f"score returns 200 (got {r.status_code})")
    body = r.json()
    check(0 <= body["score"] <= 100, f"score within [0,100] ({body['score']})")
    check(body["grade"] and body["grade_color"], "grade + colour present")
    check(len(body["breakdown"]) > 0, f"category breakdown present ({len(body['breakdown'])} categories)")
    check("report_id" in body and body["report_id"], "report persisted with id")
    check(body["resume_id"] == resume_id, "report is for the requested resume")
    check(isinstance(body["strengths"], list) and isinstance(body["recommendations"], list),
          "strengths + recommendations present")

    print("\n[GET /api/ats/report/{id} — latest scored report]")
    g = client.get(f"/api/ats/report/{resume_id}")
    check(g.status_code == 200, f"latest report 200 (got {g.status_code})")
    check(g.json()["report_id"] == body["report_id"], "latest report matches generated one")

    print("\n[History — reuse when unchanged, new row only on force]")
    r2 = client.post("/api/ats/score", json={"resume_id": resume_id})
    check(r2.json()["report_id"] == body["report_id"], "unchanged resume reuses report (no duplicate)")
    r3 = client.post("/api/ats/score", json={"resume_id": resume_id, "force": True})
    check(r3.json()["report_id"] != body["report_id"], "force creates a new history row")

    h = client.get(f"/api/ats/history/{resume_id}")
    check(h.status_code == 200, "history endpoint 200")
    check(h.json()["total"] == 2, f"history has 2 reports (got {h.json()['total']})")
    check(h.json()["reports"][0]["report_id"] == r3.json()["report_id"], "history newest-first")

    print("\n[History — do not overwrite previous reports]")
    hist_ids = [x["report_id"] for x in h.json()["reports"]]
    check(body["report_id"] in hist_ids, "original report still retrievable in history")
    item = client.get(f"/api/ats/history/report/{body['report_id']}")
    check(item.status_code == 200 and item.json()["report_id"] == body["report_id"],
          "fetch a specific historical report")

    print("\n[PDF export]")
    p = client.get(f"/api/ats/report/{resume_id}/pdf")
    check(p.status_code == 200, "pdf endpoint 200")
    check(p.headers.get("content-type") == "application/pdf", "pdf content-type")
    check(p.content.startswith(b"%PDF"), "pdf body is a valid PDF")
    check("attachment" in (p.headers.get("content-disposition") or ""), "pdf served as attachment")

    print("\n[Security + error handling]")
    as_user(other_id)
    check(client.get(f"/api/ats/report/{resume_id}").status_code == 404, "other user cannot read report")
    check(client.post("/api/ats/score", json={"resume_id": resume_id}).status_code == 404,
          "other user cannot score owner's resume")
    check(client.get(f"/api/ats/history/report/{body['report_id']}").status_code == 404,
          "other user cannot read owner's historical report")
    # Un-scored resume -> 404 on report fetch.
    db = _TestingSession()
    try:
        their = db.query(Resume).filter(Resume.user_id == other_id).first()
    finally:
        db.close()
    check(client.get(f"/api/ats/report/{their.id}").status_code == 404, "un-scored resume returns 404")

    # No active resume for a brand-new user -> 404.
    fresh_db = _TestingSession()
    try:
        u = User(full_name="N", email="noresume7@example.com", hashed_password="x", is_active=True, is_verified=True)
        fresh_db.add(u); fresh_db.commit(); fresh_db.refresh(u); fresh_uid = u.id
    finally:
        fresh_db.close()
    as_user(fresh_uid)
    check(client.post("/api/ats/score", json={}).status_code == 404, "no active resume -> 404")


if __name__ == "__main__":
    test_scoring_unit()
    test_pdf_unit()
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
