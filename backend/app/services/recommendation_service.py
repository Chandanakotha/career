"""Recommendation Service (Stage 9).

Produces the evidence-based narrative around a match score: the "Why this score?"
bullets and the final Decision Box. It reads only the factor evidence already
computed by the Matching Engine / Score Calculator — it adds no new inference.
"""

from __future__ import annotations

from app.services.score_calculator import FACTOR_LABELS, recommendation_for


class RecommendationService:
    def recommendation(self, score: int) -> str:
        return recommendation_for(score)

    def why_score(self, factors: dict, score: int, limit: int = 5) -> list[str]:
        """3-5 concise, evidence-only bullets explaining the score."""
        bullets: list[str] = []

        req = factors.get("required_skills", {})
        if req.get("applicable"):
            n, m = len(req.get("matched", [])), len(req.get("required", []))
            bullets.append(f"Matched {n} of {m} required skills.")
            missing = req.get("missing", [])
            if missing:
                bullets.append("Missing required skills: " + ", ".join(missing[:5]) + ".")

        kw = factors.get("keywords", {})
        if kw.get("applicable"):
            n, m = len(kw.get("matched", [])), len(kw.get("required", []))
            bullets.append(f"Matched {n} of {m} key job-description keywords.")

        exp = factors.get("experience", {})
        if exp.get("applicable"):
            if exp.get("determined", True):
                bullets.append(exp.get("note") or "Experience requirement evaluated.")
            else:
                bullets.append("Years of experience could not be determined from the resume.")

        edu = factors.get("education", {})
        if edu.get("applicable"):
            if edu.get("determined", True):
                bullets.append(edu.get("note") or "Education requirement evaluated.")
            else:
                bullets.append("Education/degree could not be determined from the resume.")

        if not bullets:
            bullets.append("The job description does not contain enough explicit requirements to score confidently.")
        return bullets[:limit]

    def decision(self, score: int, factors: dict, assessable: bool = True) -> dict:
        """Final decision box tuned to the score band."""
        if not assessable:
            return {
                "level": "low",
                "headline": "Not enough information to assess",
                "message": ("This job description doesn't contain enough explicit, machine-readable "
                            "requirements to evaluate a match. Consider adding a fuller JD."),
                "primary_reason": "The job description is incomplete.",
            }

        missing = factors.get("required_skills", {}).get("missing", [])

        if score >= 80:
            return {
                "level": "high",
                "headline": "Strong match — you should apply",
                "message": (f"Your resume matches most of this role's explicit requirements (score {score}). "
                            "You are a competitive candidate — tailor your resume to this JD and apply."),
                "primary_reason": None,
            }
        if score >= 60:
            focus = ", ".join(missing[:3]) if missing else "the highlighted gaps"
            return {
                "level": "medium",
                "headline": "Consider applying — with a few improvements",
                "message": (f"You match a fair share of the requirements (score {score}). Strengthening "
                            f"{focus} would make your application more competitive."),
                "primary_reason": None,
            }
        # Low: one clear primary reason.
        if missing:
            reason = "Your resume is missing most of the required skills: " + ", ".join(missing[:4]) + "."
        else:
            reason = "Your resume shows little explicit overlap with this role's core requirements."
        return {
            "level": "low",
            "headline": "Not currently a strong match",
            "message": reason,
            "primary_reason": reason,
        }
