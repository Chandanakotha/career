"""Matching Engine (Stage 8).

Compares a resume profile against a JD requirements profile and produces a
per-factor evidence report: what matched, what is missing, and — crucially —
what **cannot be determined** from the available text. It performs no scoring
(that is the Score Calculator's job) and never infers evidence that isn't there.

Every factor result carries ``applicable`` so the calculator can normalise over
only the factors the JD actually specifies, and ``determined`` so undetermined
factors (e.g. years of experience not stated on the resume) are excluded rather
than guessed.
"""

from __future__ import annotations

from app.utils import skills as skl


def _factor(matched=None, missing=None, required=None, ratio=0.0, *,
            applicable=True, determined=True, note=None) -> dict:
    return {
        "matched": sorted(matched or []),
        "missing": sorted(missing or []),
        "required": sorted(required or []),
        "ratio": round(ratio, 4),
        "applicable": applicable,
        "determined": determined,
        "note": note,
    }


class MatchingEngine:
    def compare(self, resume_profile: dict, requirements: dict) -> dict:
        """Return a dict of factor-name -> evidence result."""
        resume_skills = set(resume_profile.get("skills", set()))
        resume_text = resume_profile.get("text", "")

        factors: dict[str, dict] = {}
        factors["required_skills"] = self._skill_factor(
            requirements.get("required_skills", []), resume_skills
        )
        factors["preferred_skills"] = self._skill_factor(
            requirements.get("preferred_skills", []), resume_skills
        )
        factors["keywords"] = self._keyword_factor(
            requirements.get("keywords", []), resume_text
        )
        factors["experience"] = self._experience_factor(
            requirements.get("experience_years"), resume_profile.get("experience_years")
        )
        factors["education"] = self._education_factor(
            requirements.get("education_level", 0), resume_profile.get("education_level", 0)
        )
        factors["certifications"] = self._named_factor(
            requirements.get("certifications", []), resume_profile.get("certifications", [])
        )
        factors["soft_skills"] = self._named_factor(
            requirements.get("soft_skills", []), resume_profile.get("soft_skills", [])
        )
        return factors

    # ------------------------------------------------------------------
    def _skill_factor(self, required: list[str], resume_skills: set[str]) -> dict:
        required = list(required)
        if not required:
            return _factor(applicable=False)
        matched = [s for s in required if s in resume_skills]
        missing = [s for s in required if s not in resume_skills]
        return _factor(matched=matched, missing=missing, required=required,
                       ratio=len(matched) / len(required))

    def _keyword_factor(self, keywords: list[str], resume_text: str) -> dict:
        keywords = list(keywords)
        if not keywords:
            return _factor(applicable=False)
        low = resume_text.lower()
        matched = [k for k in keywords if skl._contains(low, k)]
        missing = [k for k in keywords if k not in matched]
        return _factor(matched=matched, missing=missing, required=keywords,
                       ratio=len(matched) / len(keywords))

    def _experience_factor(self, required_years, resume_years) -> dict:
        if not required_years:
            return _factor(applicable=False)
        if resume_years is None:
            # Do not guess: the resume doesn't state years of experience.
            return _factor(required=[f"{required_years}+ years"], applicable=True,
                           determined=False,
                           note="Years of experience could not be determined from the resume.")
        ratio = min(1.0, resume_years / required_years)
        note = f"Resume indicates ~{resume_years} yrs vs {required_years}+ required."
        return _factor(ratio=ratio, required=[f"{required_years}+ years"], note=note)

    def _education_factor(self, required_level: int, resume_level: int) -> dict:
        if not required_level:
            return _factor(applicable=False)
        req_label = skl.EDUCATION_LABELS.get(required_level, "None")
        if resume_level == 0:
            return _factor(required=[req_label], determined=False,
                           note="No degree could be determined from the resume.")
        ratio = 1.0 if resume_level >= required_level else 0.5
        res_label = skl.EDUCATION_LABELS.get(resume_level, "None")
        note = f"Resume: {res_label} vs required: {req_label}."
        return _factor(matched=[res_label], required=[req_label], ratio=ratio, note=note)

    def _named_factor(self, required: list[str], resume_items: list[str]) -> dict:
        required = list(required)
        if not required:
            return _factor(applicable=False)
        resume_set = set(resume_items)
        matched = [x for x in required if x in resume_set]
        missing = [x for x in required if x not in resume_set]
        return _factor(matched=matched, missing=missing, required=required,
                       ratio=len(matched) / len(required))
