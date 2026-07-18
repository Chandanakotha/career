"""Resume Matcher Service (Stage 8) — orchestration.

Builds the active resume's profile **once** and matches it against many job
descriptions, wiring together the parsing, matching and scoring layers:

    active resume --(Stage 6 parser)--> resume profile
    job description --(JD Parser)------> requirements profile   (cached on the JD)
    (resume profile, requirements) --(Matching Engine)--> evidence
    evidence --(Score Calculator)--> score + recommendation --> persisted JDMatch

Performance: the resume is parsed only once per match run (not per JD), and each
JD's requirements are parsed once and cached on the row, so re-matching an
unchanged resume/JD does no redundant work.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.repositories.jd_match_repository import JDMatchRepository
from app.repositories.job_repository import JobRepository
from app.services.ats_parser_service import ATSParserService
from app.services.jd_parser_service import JDParserService
from app.services.matching_engine import MatchingEngine
from app.services.resume_service import ResumeService, ResumeServiceError
from app.services.score_calculator import ScoreCalculator
from app.utils import skills as skl


class ResumeMatcherService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.resumes = ResumeService(db)
        self.parser = ATSParserService(db, resume_service=self.resumes)
        self.jd_parser = JDParserService()
        self.engine = MatchingEngine()
        self.calculator = ScoreCalculator()
        self.jobs = JobRepository(db)
        self.matches = JDMatchRepository(db)

    # ------------------------------------------------------------------
    def get_active_resume(self, user_id: int) -> Resume:
        active = self.resumes.repo.get_active(user_id)
        if active is None:
            raise ResumeServiceError(
                404, "No active resume found. Upload or select an active resume first."
            )
        return active

    def build_resume_profile(self, user_id: int) -> tuple[Resume, dict]:
        """Parse the active resume once and derive its evidence profile."""
        resume = self.get_active_resume(user_id)
        try:
            _, parsed = self.parser.parse(user_id, resume.id)
        except ResumeServiceError:
            raise
        text = parsed.full_text or ""
        profile = {
            "text": text,
            "skills": sorted(skl.flatten_skills(skl.extract_skills(text))),
            "experience_years": skl.detect_experience_years(text),
            "education_level": skl.detect_education_level(text),
            "certifications": skl.extract_named(text, skl.CERTIFICATIONS),
            "soft_skills": skl.extract_named(text, skl.SOFT_SKILLS),
        }
        return resume, profile

    # ------------------------------------------------------------------
    def _requirements_for(self, jd) -> dict:
        """Return a JD's requirements profile, parsing + caching it on first use."""
        if jd.requirements:
            return jd.requirements
        requirements = self.jd_parser.build_requirements(jd.jd_text or "")
        jd.requirements = requirements
        self.db.flush()
        return requirements

    def match_one(self, resume: Resume, resume_profile: dict, jd) -> dict:
        """Compute + persist the match between a resume and a single JD."""
        requirements = self._requirements_for(jd)
        factors = self.engine.compare(resume_profile, requirements)
        result = self.calculator.calculate(factors)

        row = self.matches.upsert(
            resume_id=resume.id,
            jd_id=jd.id,
            match_score=result["score"],
            recommendation=result["recommendation"],
            reason=result["reason"],
            strengths=result["strengths"],
            missing_skills=result["missing_skills"],
            preparation=result["preparation"],
            breakdown=result["breakdown"],
        )
        return {"jd_id": jd.id, "match": row, "result": result}

    def match_all(self, user_id: int, jd_ids: Optional[list[int]] = None) -> dict:
        """Match the active resume against all (or the given) JDs. Parses once."""
        resume, profile = self.build_resume_profile(user_id)

        all_jobs = self.jobs.list_for_user(user_id)
        if jd_ids is not None:
            wanted = set(jd_ids)
            jobs = [j for j in all_jobs if j.id in wanted]
        else:
            jobs = all_jobs

        if not jobs:
            raise ResumeServiceError(404, "No job descriptions to match. Upload a JD first.")

        matched = 0
        try:
            for jd in jobs:
                self.match_one(resume, profile, jd)
                matched += 1
            self.matches.commit()
        except Exception:
            self.db.rollback()
            raise

        return {"resume_id": resume.id, "resume_name": resume.resume_name, "matched": matched}
