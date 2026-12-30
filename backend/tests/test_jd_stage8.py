"""Stage 8 verification — multiple JD matching.

Unit-tests the skills/JD parsing, matching engine and score calculator, then
drives the full HTTP API over a temporary SQLite DB (upload paste + TXT/PDF/DOCX,
match, list with search/sort/filter/pagination, summary, get, delete, security,
error handling). Run with the project venv:

    ./venv/bin/python tests/test_jd_stage8.py
"""

from __future__ import annotations

import io
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz  # noqa: E402
import docx  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

_tmp = tempfile.mkdtemp(prefix="jd_stage8_")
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
from app.models.job_description import JobDescription  # noqa: E402
from app.services.resume_service import ResumeService  # noqa: E402
from app.services.jd_parser_service import JDParserService  # noqa: E402
from app.services.matching_engine import MatchingEngine  # noqa: E402
from app.services.score_calculator import ScoreCalculator, recommendation_for  # noqa: E402
from app.utils import skills as skl  # noqa: E402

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
    print("\n[Skills + JD parsing — unit]")
    text = "Requirements: Python, React, FastAPI and PostgreSQL. Experience with Docker and AWS."
    skills = skl.flatten_skills(skl.extract_skills(text))
    check({"Python", "React", "FastAPI", "PostgreSQL", "Docker", "AWS"} <= skills, "extract_skills finds known skills")
    check("Rust" not in skills, "does not hallucinate absent skills")
    check(skl.detect_experience_years("5+ years of experience") == 5, "detects experience years")
    check(skl.detect_experience_years("no numbers here") is None, "experience None when absent")
    check(skl.detect_education_level("Bachelor of Science") == 2, "detects bachelor level")

    parser = JDParserService()
    req = parser.build_requirements(
        "Requirements: Python, FastAPI. 3+ years. Preferred: React, AWS."
    )
    check("Python" in req["required_skills"] and "FastAPI" in req["required_skills"], "required skills parsed")
    check("React" in req["preferred_skills"] and "AWS" in req["preferred_skills"], "preferred skills parsed")
    check(req["experience_years"] == 3, "JD experience parsed")

    print("\n[Matching engine + score calculator — unit]")
    engine, calc = MatchingEngine(), ScoreCalculator()
    resume_profile = {
        "text": "Python FastAPI PostgreSQL Docker. 5 years of experience. Bachelor of Science.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "experience_years": 5, "education_level": 2, "certifications": [], "soft_skills": [],
    }
    # Perfect required-skill match.
    strong = {"required_skills": ["Python", "FastAPI", "PostgreSQL"], "preferred_skills": [],
              "keywords": [], "experience_years": 3, "education_level": 2,
              "certifications": [], "soft_skills": []}
    r = calc.calculate(engine.compare(resume_profile, strong))
    check(r["score"] >= 90, f"strong match scores high ({r['score']})")
    check(r["recommendation"] == "Highly Recommended", "strong match -> Highly Recommended")
    check(r["missing_skills"] == [], "no missing skills on full match")

    # Weak match — none of the required skills present.
    weak = {"required_skills": ["Rust", "Go", "Kubernetes", "Cassandra"], "preferred_skills": [],
            "keywords": [], "experience_years": 8, "education_level": 0,
            "certifications": [], "soft_skills": []}
    rw = calc.calculate(engine.compare(resume_profile, weak))
    check(rw["score"] < 60, f"weak match scores low ({rw['score']})")
    check(rw["recommendation"] == "Not Recommended", "weak match -> Not Recommended")
    check(len(rw["missing_skills"]) == 4, "missing skills listed for weak match")

    # Undetermined experience is excluded, not guessed.
    resume_no_exp = {**resume_profile, "experience_years": None}
    comp = engine.compare(resume_no_exp, {"required_skills": ["Python"], "preferred_skills": [],
                                          "keywords": [], "experience_years": 5,
                                          "education_level": 0, "certifications": [], "soft_skills": []})
    check(comp["experience"]["applicable"] and not comp["experience"]["determined"],
          "undetermined experience flagged, not guessed")
    res = calc.calculate(comp)
    exp_entry = next(b for b in res["breakdown"] if b["factor"] == "experience")
    check(exp_entry["percentage"] is None, "undetermined factor has no percentage")

    # No explicit requirements -> cannot assess.
    empty = calc.calculate(engine.compare(resume_profile, {"required_skills": [], "preferred_skills": [],
                                                           "keywords": [], "experience_years": None,
                                                           "education_level": 0, "certifications": [], "soft_skills": []}))
    check(empty["score"] == 0 and empty["recommendation"] == "Cannot Assess", "no evidence -> Cannot Assess")

    check(recommendation_for(95) == "Highly Recommended" and recommendation_for(55) == "Not Recommended",
          "recommendation bands correct")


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
        "SKILLS", "Python, JavaScript, React, FastAPI, PostgreSQL, Docker, AWS",
        "EXPERIENCE", "Built scalable APIs with FastAPI and PostgreSQL.",
        "EDUCATION", "Bachelor of Science in Computer Science",
    ]
    y = 60
    for ln in lines:
        page.insert_text((60, y), ln, fontsize=12)
        y += 22
    return doc.tobytes()


def jd_pdf(text):
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for ln in text.split("\n"):
        page.insert_text((60, y), ln, fontsize=11)
        y += 18
    return doc.tobytes()


def jd_docx(text):
    d = docx.Document()
    for ln in text.split("\n"):
        d.add_paragraph(ln)
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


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


STRONG_JD = "Requirements: Python, React, FastAPI, PostgreSQL, Docker. 3+ years experience. Bachelor's degree required."
MEDIUM_JD = "Requirements: Python, Java, MongoDB, Docker. 4+ years experience."
WEAK_JD = "Requirements: Rust, Golang, Kubernetes, Cassandra, Elasticsearch. 8+ years experience."


def test_api():
    client = TestClient(app)
    user_id = seed("owner8@example.com")
    other_id = seed("intruder8@example.com")
    as_user(user_id)

    print("\n[POST /api/jobs/upload — paste + files]")
    r1 = client.post("/api/jobs/upload", data={"jd_text": STRONG_JD, "company_name": "Acme", "job_title": "Backend Engineer"})
    check(r1.status_code == 201, f"paste upload 201 (got {r1.status_code})")
    check(r1.json()["company_name"] == "Acme", "paste stores company")

    r2 = client.post("/api/jobs/upload",
                     data={"company_name": "Globex", "job_title": "Platform Engineer"},
                     files={"file": ("jd.txt", WEAK_JD.encode(), "text/plain")})
    check(r2.status_code == 201, f"TXT upload 201 (got {r2.status_code})")

    r3 = client.post("/api/jobs/upload",
                     data={"company_name": "Initech", "job_title": "Software Engineer"},
                     files={"file": ("jd.pdf", jd_pdf(MEDIUM_JD), "application/pdf")})
    check(r3.status_code == 201, f"PDF upload 201 (got {r3.status_code})")

    r4 = client.post("/api/jobs/upload",
                     data={"company_name": "Umbrella", "job_title": "Data Engineer"},
                     files={"file": ("jd.docx", jd_docx(STRONG_JD), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    check(r4.status_code == 201, f"DOCX upload 201 (got {r4.status_code})")

    print("\n[POST /api/jobs/match — active resume vs all]")
    m = client.post("/api/jobs/match", json={})
    check(m.status_code == 200, f"match 200 (got {m.status_code})")
    check(m.json()["matched"] == 4, f"matched all 4 JDs (got {m.json()['matched']})")

    print("\n[GET /api/jobs — list + matches + summary]")
    g = client.get("/api/jobs")
    check(g.status_code == 200, "list 200")
    body = g.json()
    check(body["total"] == 4, f"4 JDs listed (got {body['total']})")
    check(all(j["match"] is not None for j in body["jobs"]), "every JD has a match")
    by_company = {j["company_name"]: j["match"]["match_score"] for j in body["jobs"]}
    check(by_company["Acme"] >= 80, f"strong JD scores high ({by_company['Acme']})")
    check(by_company["Globex"] < 60, f"weak JD scores low ({by_company['Globex']})")
    check(by_company["Acme"] > by_company["Initech"] > by_company["Globex"], "scores ordered strong>medium>weak")

    print("\n[Summary values]")
    s = body["summary"]
    scores = list(by_company.values())
    check(s["total_jds"] == 4, "summary total = 4")
    check(s["highest"] == max(scores) and s["lowest"] == min(scores), "summary highest/lowest correct")
    check(s["average"] == round(sum(scores) / len(scores)), "summary average correct")
    check(s["recommended_count"] == sum(1 for x in scores if x >= 80), "recommended count correct")
    check(s["not_recommended_count"] == sum(1 for x in scores if x < 60), "not-recommended count correct")

    print("\n[Sorting]")
    desc = client.get("/api/jobs?sort=score_desc").json()["jobs"]
    check(desc[0]["match"]["match_score"] >= desc[-1]["match"]["match_score"], "score_desc sorts high->low")
    asc = client.get("/api/jobs?sort=score_asc").json()["jobs"]
    check(asc[0]["match"]["match_score"] <= asc[-1]["match"]["match_score"], "score_asc sorts low->high")
    comp = client.get("/api/jobs?sort=company").json()["jobs"]
    check([j["company_name"] for j in comp] == sorted(j["company_name"] for j in comp), "company sort alphabetical")

    print("\n[Filtering]")
    f80 = client.get("/api/jobs?filter=80").json()
    check(all(j["match"]["match_score"] >= 80 for j in f80["jobs"]), "filter 80+ returns only >=80")
    frec = client.get("/api/jobs?filter=recommended").json()
    check(all(j["match"]["match_score"] >= 80 for j in frec["jobs"]), "recommended filter >=80")
    fbelow = client.get("/api/jobs?filter=below60").json()
    check(all(j["match"]["match_score"] < 60 for j in fbelow["jobs"]), "below60 filter <60")

    print("\n[Search]")
    sr = client.get("/api/jobs?search=globex").json()
    check(sr["total"] == 1 and sr["jobs"][0]["company_name"] == "Globex", "search by company")
    kw = client.get("/api/jobs?search=cassandra").json()
    check(kw["total"] == 1, "search by keyword in JD text")

    print("\n[Pagination]")
    p = client.get("/api/jobs?page=1&page_size=2").json()
    check(len(p["jobs"]) == 2 and p["total"] == 4, "pagination limits page size")

    print("\n[GET /api/jobs/{id} + DELETE]")
    check([j["company_name"] for j in body["jobs"]] == ["Umbrella", "Initech", "Globex", "Acme"],
          "newest first, even when saved in the same second")
    jd_id = next(j["id"] for j in body["jobs"] if j["company_name"] == "Acme")
    one = client.get(f"/api/jobs/{jd_id}")
    check(one.status_code == 200 and "jd_text" in one.json(), "get single JD with full text")
    d = client.delete(f"/api/jobs/{jd_id}")
    check(d.status_code == 200, "delete JD 200")
    check(client.get("/api/jobs").json()["total"] == 3, "JD removed from list")

    print("\n[Error handling]")
    dup = client.post("/api/jobs/upload", data={"jd_text": MEDIUM_JD, "company_name": "Initech", "job_title": "Software Engineer"})
    check(dup.status_code == 409, f"duplicate upload rejected (got {dup.status_code})")
    empty = client.post("/api/jobs/upload", data={"jd_text": "   "})
    check(empty.status_code == 400, "empty JD rejected")
    bad = client.post("/api/jobs/upload", data={"company_name": "X", "job_title": "Y"},
                      files={"file": ("jd.rtf", b"junk", "application/rtf")})
    check(bad.status_code == 400, "unsupported file type rejected")

    print("\n[No active resume]")
    no_resume_id = seed("noresume8@example.com", with_resume=False)
    as_user(no_resume_id)
    client.post("/api/jobs/upload", data={"jd_text": STRONG_JD, "company_name": "Z", "job_title": "Eng"})
    nm = client.post("/api/jobs/match", json={})
    check(nm.status_code == 404, f"match without active resume -> 404 (got {nm.status_code})")

    print("\n[Security — ownership]")
    as_user(other_id)
    check(client.get("/api/jobs").json()["total"] == 0, "other user sees none of owner's JDs")
    check(client.get(f"/api/jobs/{body['jobs'][1]['id']}").status_code == 404, "other user cannot read owner's JD")
    check(client.delete(f"/api/jobs/{body['jobs'][1]['id']}").status_code == 404, "other user cannot delete owner's JD")


if __name__ == "__main__":
    test_units()
    test_api()
    print(f"\n{'='*50}")
    print(f"  Passed: {_passed}   Failed: {_failed}")
    print(f"{'='*50}")
    sys.exit(1 if _failed else 0)
