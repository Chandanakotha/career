"""Stage 9 verification — single-JD analysis + Mark as Applied.

Unit-tests the recommendation / keyword-comparison / preparation services, then
drives the full API over a temporary SQLite DB (analysis sections, evidence
accuracy, no-guessing, apply/unapply, reuse, security, error handling).

    ./venv/bin/python tests/test_jd_stage9.py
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

_tmp = tempfile.mkdtemp(prefix="jd_stage9_")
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
from app.services.recommendation_service import RecommendationService  # noqa: E402
from app.services.keyword_comparison_service import KeywordComparisonService  # noqa: E402
from app.services.preparation_service import PreparationService  # noqa: E402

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
# Unit
# ---------------------------------------------------------------------------

def test_units():
    print("\n[Recommendation service — unit]")
    rec = RecommendationService()
    factors = {
        "required_skills": {"applicable": True, "determined": True, "matched": ["Python", "React"], "missing": ["Go"], "required": ["Python", "React", "Go"]},
        "keywords": {"applicable": True, "determined": True, "matched": ["api"], "missing": ["microservices"], "required": ["api", "microservices"]},
        "experience": {"applicable": True, "determined": False, "note": None},
    }
    why = rec.why_score(factors, 72)
    check(3 <= len(why) <= 5, f"why_score gives 3-5 bullets ({len(why)})")
    check(any("2 of 3 required" in b for b in why), "why_score cites matched/required counts")
    check(any("could not be determined" in b.lower() for b in why), "why_score flags undetermined experience")

    high = rec.decision(88, factors)
    check(high["level"] == "high" and "apply" in high["message"].lower(), "high decision recommends applying")
    med = rec.decision(68, factors)
    check(med["level"] == "medium" and "Go" in med["message"], "medium decision names improvements")
    low = rec.decision(40, factors)
    check(low["level"] == "low" and low["primary_reason"], "low decision gives ONE primary reason")
    na = rec.decision(0, {}, assessable=False)
    check(na["level"] == "low" and "incomplete" in na["primary_reason"].lower(), "incomplete JD handled")

    print("\n[Keyword comparison — unit]")
    kc = KeywordComparisonService()
    cmp = kc.compare(["python", "kafka", "docker"], "Experienced in Python and Docker.")
    check(cmp["matched"] == ["python", "docker"] and cmp["missing"] == ["kafka"], "keyword compare is literal (no guessing)")
    fb = kc.from_breakdown([{"factor": "keywords", "matched": ["a"], "missing": ["b"]}])
    check(fb == {"matched": ["a"], "missing": ["b"]}, "keyword reuse from stored breakdown")

    print("\n[Preparation service — unit]")
    prep = PreparationService()
    items = prep.preparation(["SQL", "Docker", "UnknownSkill"], [])
    check(any("SQL joins" in i for i in items), "prep uses templated phrasing for known skills")
    check(any("UnknownSkill" in i for i in items), "prep falls back to 'Review <skill>' for unknowns")
    imps = prep.resume_improvements(["Python", "React"], {"experience": {"applicable": True, "determined": False}})
    check(any("Python" in i for i in imps), "resume improvements reference matched skills")
    check(not any("fake" in i.lower() for i in imps), "no fake-content suggestions")
    check(len(imps) <= 5, "resume improvements are concise")


# ---------------------------------------------------------------------------
# Integration
# ---------------------------------------------------------------------------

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
    lines = [
        "Jordan Blake", "jordan@example.com | (415) 555-0100",
        "SUMMARY", "Software engineer with 5 years of experience.",
        "SKILLS", "Python, JavaScript, React, FastAPI, PostgreSQL, Docker",
        "EXPERIENCE", "Built scalable APIs with FastAPI and PostgreSQL.",
        "EDUCATION", "Bachelor of Science in Computer Science",
    ]
    y = 60
    for ln in lines:
        page.insert_text((60, y), ln, fontsize=12)
        y += 22
    return doc.tobytes()


def seed(email, with_resume=True):
    db = _TestingSession()
    try:
        user = User(full_name="U", email=email, hashed_password="x", is_active=True, is_verified=True)
        db.add(user); db.commit(); db.refresh(user)
        if with_resume:
            ResumeService(db).upload(
                user_id=user.id, filename="resume.pdf", content_type="application/pdf",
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


STRONG_JD = ("Responsibilities: Build and maintain web APIs and backend services.\n"
             "Requirements: Python, React, FastAPI, PostgreSQL, Docker. 3+ years experience. "
             "Bachelor's degree required.\nPreferred: Kubernetes, AWS.")
WEAK_JD = "Requirements: Rust, Golang, Kubernetes, Cassandra, Elasticsearch. 8+ years experience."


def upload_jd(client, text, company, title):
    r = client.post("/api/jobs/upload", data={"jd_text": text, "company_name": company, "job_title": title})
    return r.json()["id"]


def test_api():
    client = TestClient(app)
    user_id = seed("owner9@example.com")
    other_id = seed("intruder9@example.com")
    as_user(user_id)

    strong_id = upload_jd(client, STRONG_JD, "Acme", "Backend Engineer")
    weak_id = upload_jd(client, WEAK_JD, "Globex", "Systems Engineer")

    print("\n[GET /api/jobs/{id}/analysis — reuse-generates match]")
    a = client.get(f"/api/jobs/{strong_id}/analysis")
    check(a.status_code == 200, f"analysis 200 (got {a.status_code})")
    an = a.json()
    check(an["company_name"] == "Acme" and an["job_title"] == "Backend Engineer", "page header fields present")
    check(an["match_score"] >= 80 and an["recommendation"] == "Recommended" or an["recommendation"] == "Highly Recommended",
          f"strong JD recommended ({an['match_score']}, {an['recommendation']})")
    check(an["recommendation_color"] in ("green", "light-green"), "recommendation colour matches high score")

    print("\n[Section accuracy — evidence only]")
    check(3 <= len(an["why_score"]) <= 5, f"why-score 3-5 bullets ({len(an['why_score'])})")
    check(set(an["strengths"]) <= {"Python", "React", "FastAPI", "PostgreSQL", "Docker", "JavaScript"},
          "strengths only include real resume+JD overlaps")
    check("Python" in an["strengths"] and "FastAPI" in an["strengths"], "matched skills detected as strengths")
    # Missing: Kubernetes/AWS are PREFERRED -> optional (not critical).
    check("Kubernetes" in an["missing"]["optional"], "preferred missing skill is optional, not critical")
    check("Docker" not in an["missing"]["critical"] and "Docker" not in an["missing"]["optional"], "matched skill not listed as missing")
    check(all(k not in an["strengths"] for k in an["missing"]["critical"]), "no skill is both strength and missing")

    print("\n[Preparation + improvements + keywords]")
    check(isinstance(an["preparation"], list), "preparation list present")
    check(an["jd_summary"]["role"] == "Backend Engineer", "JD summary role = title")
    check("Python" in an["jd_summary"]["required_technologies"], "JD summary lists required technologies")
    check("Kubernetes" in an["jd_summary"]["preferred_qualifications"], "JD summary lists preferred quals")
    check(len(an["jd_summary"]["responsibilities"]) >= 1, "JD summary extracts responsibilities")
    check(all(kw for kw in an["keywords"]["missing"]) or an["keywords"]["missing"] == [], "keyword comparison present")
    check(all("fake" not in s.lower() for s in an["resume_improvements"]), "no fake suggestions")

    print("\n[Weak JD decision box]")
    wa = client.get(f"/api/jobs/{weak_id}/analysis").json()
    check(wa["match_score"] < 60 and wa["decision"]["level"] == "low", f"weak JD -> low decision ({wa['match_score']})")
    check(wa["decision"]["primary_reason"], "low decision has a single primary reason")
    check(len(wa["missing"]["critical"]) >= 3, "weak JD lists critical missing skills")

    print("\n[Reuse — second analysis doesn't error / stays consistent]")
    a2 = client.get(f"/api/jobs/{strong_id}/analysis").json()
    check(a2["match_score"] == an["match_score"], "re-analysis reuses stored match (consistent score)")

    print("\n[POST /api/jobs/{id}/apply — Mark as Applied]")
    check(an["applied"] is False, "not applied initially")
    ap = client.post(f"/api/jobs/{strong_id}/apply")
    check(ap.status_code == 200 and ap.json()["applied"] is True, "apply succeeds")
    appn = ap.json()["application"]
    check(appn["company_name"] == "Acme" and appn["job_title"] == "Backend Engineer", "application auto-populated company/title")
    check(appn["status"] == "Applied", "application status defaults to Applied")

    # Reflected in analysis + an application row exists.
    check(client.get(f"/api/jobs/{strong_id}/analysis").json()["applied"] is True, "analysis reflects applied=true")
    db = _TestingSession()
    try:
        count = db.query(Application).filter(Application.jd_id == strong_id).count()
    finally:
        db.close()
    check(count == 1, "one application row created")

    # Idempotent apply.
    ap2 = client.post(f"/api/jobs/{strong_id}/apply")
    db = _TestingSession()
    try:
        count2 = db.query(Application).filter(Application.jd_id == strong_id).count()
    finally:
        db.close()
    check(ap2.status_code == 200 and count2 == 1, "apply is idempotent (no duplicate row)")

    print("\n[DELETE /api/jobs/{id}/apply — unmark]")
    un = client.delete(f"/api/jobs/{strong_id}/apply")
    check(un.status_code == 200 and un.json()["applied"] is False, "unmark succeeds")
    db = _TestingSession()
    try:
        count3 = db.query(Application).filter(Application.jd_id == strong_id).count()
    finally:
        db.close()
    check(count3 == 0, "application row removed on unmark")
    check(client.get(f"/api/jobs/{strong_id}/analysis").json()["applied"] is False, "analysis reflects applied=false")

    print("\n[Error handling]")
    check(client.get("/api/jobs/999999/analysis").status_code == 404, "missing JD -> 404")
    check(client.post("/api/jobs/999999/apply").status_code == 404, "apply on missing JD -> 404")

    no_resume_id = seed("noresume9@example.com", with_resume=False)
    as_user(no_resume_id)
    nr_jd = upload_jd(client, STRONG_JD, "Z", "Eng")
    check(client.get(f"/api/jobs/{nr_jd}/analysis").status_code == 404, "analysis without active resume -> 404")

    print("\n[Security — ownership]")
    as_user(other_id)
    check(client.get(f"/api/jobs/{strong_id}/analysis").status_code == 404, "other user cannot analyze owner's JD")
    check(client.post(f"/api/jobs/{strong_id}/apply").status_code == 404, "other user cannot apply to owner's JD")
    check(client.delete(f"/api/jobs/{strong_id}/apply").status_code == 404, "other user cannot unmark owner's JD")


if __name__ == "__main__":
    test_units()
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
