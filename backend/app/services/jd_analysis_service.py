"""JD Analysis Service (Stage 9) — orchestration.

Assembles the detailed, single-JD analysis by **reusing the Stage 8 match**: it
reads the stored match evidence (score, matched/missing skills, keyword factor,
breakdown) and layers the narrative sections on top via the Recommendation,
Keyword-Comparison and Preparation services. The resume is only re-parsed when no
match exists yet for the active resume — otherwise nothing expensive is repeated.

No section invents information: every strength, missing item, keyword and prep
topic traces back to explicit evidence in the resume or JD.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.repositories.jd_match_repository import JDMatchRepository
from app.repositories.job_repository import JobRepository
from app.services.application_service import ApplicationService
from app.services.keyword_comparison_service import KeywordComparisonService
from app.services.preparation_service import PreparationService
from app.services.recommendation_service import RecommendationService
from app.services.resume_matcher_service import ResumeMatcherService
from app.services.resume_service import ResumeServiceError

# Score band -> colour key (shared with the frontend palette).
_SCORE_COLORS = [(90, "green"), (80, "light-green"), (70, "yellow"), (60, "orange"), (0, "red")]

_RESP_MARKERS = ("responsibilities", "what you'll do", "what you will do", "you will", "the role")


def _color_for(score: int) -> str:
    for threshold, color in _SCORE_COLORS:
        if score >= threshold:
            return color
    return "red"


class JDAnalysisService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.jobs = JobRepository(db)
        self.match_repo = JDMatchRepository(db)
        self.matcher = ResumeMatcherService(db)
        self.recommendations = RecommendationService()
        self.keywords = KeywordComparisonService()
        self.preparation = PreparationService()
        self.applications = ApplicationService(db)

    # ------------------------------------------------------------------
    def _get_jd(self, user_id: int, jd_id: int):
        jd = self.jobs.get_by_id(jd_id, user_id)
        if jd is None:
            raise ResumeServiceError(404, "Job description not found.")
        return jd

    def _ensure_match(self, user_id: int, jd):
        """Return the match for the active resume + JD, generating it once if needed."""
        resume = self.matcher.get_active_resume(user_id)  # raises 404 if none
        match = self.match_repo.get(resume.id, jd.id)
        if match is None:
            # Parse the resume once and match this JD, then persist.
            _, profile = self.matcher.build_resume_profile(user_id)
            result = self.matcher.match_one(resume, profile, jd)
            self.match_repo.commit()
            match = result["match"]
        return resume, match

    # ------------------------------------------------------------------
    def analyze(self, user_id: int, jd_id: int) -> dict:
        jd = self._get_jd(user_id, jd_id)
        resume, match = self._ensure_match(user_id, jd)

        breakdown = match.breakdown or []
        factors = self._factors_from_breakdown(breakdown)
        score = match.match_score
        assessable = bool(breakdown) and match.recommendation != "Cannot Assess"

        strengths = list(match.strengths or [])
        missing = self._split_missing(factors)
        keyword_cmp = self.keywords.from_breakdown(breakdown)

        return {
            "jd_id": jd.id,
            "company_name": jd.company_name,
            "job_title": jd.job_title,
            "source": jd.source,
            "resume_name": resume.resume_name,
            "match_score": score,
            "recommendation": match.recommendation,
            "recommendation_color": _color_for(score),
            "last_analyzed_at": match.updated_at.isoformat() if match.updated_at else None,
            "applied": self.applications.is_applied(user_id, jd.id),
            "assessable": assessable,
            # Section 1
            "why_score": self.recommendations.why_score(factors, score),
            # Section 2
            "strengths": strengths,
            # Section 3
            "missing": missing,
            # Section 4
            "preparation": self.preparation.preparation(
                missing["critical"], missing["optional"]
            ),
            # Section 5
            "resume_improvements": self.preparation.resume_improvements(strengths, factors),
            # Section 6
            "keywords": keyword_cmp,
            # Section 7
            "jd_summary": self._jd_summary(jd),
            # Section 8
            "decision": self.recommendations.decision(score, factors, assessable),
            # Progress indicators
            "breakdown": breakdown,
        }

    # ------------------------------------------------------------------
    def _factors_from_breakdown(self, breakdown: list[dict]) -> dict:
        """Reconstruct the engine-style factor map from the stored breakdown.

        Only applicable factors are stored, so each present entry is applicable.
        """
        factors: dict[str, dict] = {}
        for entry in breakdown:
            key = entry.get("factor")
            matched = list(entry.get("matched", []))
            missing = list(entry.get("missing", []))
            factors[key] = {
                "applicable": True,
                "determined": entry.get("determined", True),
                "matched": matched,
                "missing": missing,
                "required": matched + missing,
                "note": entry.get("note"),
                "percentage": entry.get("percentage"),
            }
        return factors

    def _split_missing(self, factors: dict) -> dict:
        """Critical = missing required skills + certifications; optional = preferred + soft skills."""
        critical: list[str] = []
        optional: list[str] = []
        critical += factors.get("required_skills", {}).get("missing", [])
        critical += factors.get("certifications", {}).get("missing", [])
        optional += factors.get("preferred_skills", {}).get("missing", [])
        optional += factors.get("soft_skills", {}).get("missing", [])
        # Preserve order, de-dupe.
        return {"critical": _dedupe(critical), "optional": _dedupe(optional)}

    def _jd_summary(self, jd) -> dict:
        req = jd.requirements or {}
        return {
            "role": jd.job_title,
            "responsibilities": self._extract_responsibilities(jd.jd_text or ""),
            "required_technologies": list(req.get("required_skills", [])),
            "preferred_qualifications": list(req.get("preferred_skills", []))
            + list(req.get("certifications", [])),
        }

    def _extract_responsibilities(self, text: str, limit: int = 5) -> list[str]:
        """Pull a few responsibility lines from the JD (evidence, not invented)."""
        lines = [ln.strip(" \t-•*") for ln in text.splitlines()]
        low = text.lower()
        start = None
        for marker in _RESP_MARKERS:
            pos = low.find(marker)
            if pos != -1:
                start = pos if start is None else min(start, pos)
        out: list[str] = []
        if start is not None:
            after = text[start:]
            for ln in after.splitlines()[1:]:
                clean = ln.strip(" \t-•*")
                if len(clean) >= 15 and not clean.endswith(":"):
                    out.append(clean[:160])
                if len(out) >= limit:
                    break
        if not out:
            # Fallback: the first few substantive sentences.
            sentences = re.split(r"(?<=[.!?])\s+", text)
            out = [s.strip()[:160] for s in sentences if len(s.strip()) >= 25][:limit]
        return out


def _dedupe(items: list[str]) -> list[str]:
    seen, out = set(), []
    for x in items:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out
