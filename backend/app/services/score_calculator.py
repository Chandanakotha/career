"""Score Calculator (Stage 8).

Converts the Matching Engine's per-factor evidence into a single 0-100 match
score, a recommendation band, and an evidence-based, human-readable reason.

Rules:
  * The score is a **weighted average over applicable + determined factors only**.
    Factors the JD doesn't specify are skipped; factors that cannot be determined
    from the resume (e.g. unstated years of experience) are excluded rather than
    guessed — and called out explicitly in the reason.
  * If nothing at all is determinable, the score is 0 and the recommendation says
    the match cannot be assessed.
"""

from __future__ import annotations

from typing import Optional

# Factor weights (relative importance). Only applicable+determined factors count.
FACTOR_WEIGHTS: dict[str, int] = {
    "required_skills": 40,
    "preferred_skills": 10,
    "keywords": 15,
    "experience": 15,
    "education": 10,
    "certifications": 5,
    "soft_skills": 5,
}

FACTOR_LABELS: dict[str, str] = {
    "required_skills": "Required Skills",
    "preferred_skills": "Preferred Skills",
    "keywords": "Keywords",
    "experience": "Experience",
    "education": "Education",
    "certifications": "Certifications",
    "soft_skills": "Soft Skills",
}

# Recommendation bands (score -> label).
RECOMMENDATION_BANDS = [
    (90, "Highly Recommended"),
    (80, "Recommended"),
    (70, "Consider Applying"),
    (60, "Apply Only If Interested"),
    (0, "Not Recommended"),
]


def recommendation_for(score: int) -> str:
    for threshold, label in RECOMMENDATION_BANDS:
        if score >= threshold:
            return label
    return "Not Recommended"


class ScoreCalculator:
    def __init__(self, weights: Optional[dict[str, int]] = None) -> None:
        self.weights = weights or FACTOR_WEIGHTS

    def calculate(self, factors: dict) -> dict:
        breakdown: list[dict] = []
        total_weight = 0
        weighted_sum = 0.0

        for key, weight in self.weights.items():
            factor = factors.get(key)
            if not factor or not factor.get("applicable"):
                continue
            entry = {
                "factor": key,
                "label": FACTOR_LABELS.get(key, key),
                "weight": weight,
                "determined": factor.get("determined", True),
                "matched": factor.get("matched", []),
                "missing": factor.get("missing", []),
                "note": factor.get("note"),
            }
            if factor.get("determined", True):
                ratio = factor.get("ratio", 0.0)
                entry["percentage"] = round(ratio * 100)
                total_weight += weight
                weighted_sum += weight * ratio
            else:
                entry["percentage"] = None  # cannot be determined
            breakdown.append(entry)

        score = round(100 * weighted_sum / total_weight) if total_weight else 0
        score = max(0, min(100, score))
        recommendation = recommendation_for(score) if total_weight else "Cannot Assess"

        return {
            "score": score,
            "recommendation": recommendation,
            "reason": self._reason(factors, breakdown, total_weight),
            "strengths": self._strengths(factors),
            "missing_skills": self._missing(factors),
            "preparation": self._preparation(factors),
            "breakdown": breakdown,
        }

    # ------------------------------------------------------------------
    def _reason(self, factors: dict, breakdown: list[dict], total_weight: int) -> str:
        if not total_weight:
            return ("The job description does not contain enough explicit, machine-readable "
                    "requirements to assess a match.")
        parts: list[str] = []
        req = factors.get("required_skills", {})
        if req.get("applicable"):
            n_match, n_req = len(req["matched"]), len(req["required"])
            parts.append(f"Matched {n_match} of {n_req} required skills")
            if req["missing"]:
                parts.append("missing " + ", ".join(req["missing"][:6]))
        # Surface undetermined factors explicitly (never guessed).
        undetermined = [FACTOR_LABELS.get(k, k) for k, f in factors.items()
                        if f.get("applicable") and not f.get("determined", True)]
        if undetermined:
            parts.append("could not determine " + ", ".join(undetermined).lower() + " from the resume")
        return ". ".join(p[0].upper() + p[1:] for p in parts) + "." if parts else \
            "Match assessed from the explicit evidence in the resume and job description."

    def _strengths(self, factors: dict) -> list[str]:
        strengths: list[str] = []
        for key in ("required_skills", "preferred_skills"):
            f = factors.get(key, {})
            strengths.extend(f.get("matched", []))
        # Dedupe, preserve order.
        seen, out = set(), []
        for s in strengths:
            if s not in seen:
                seen.add(s)
                out.append(s)
        return out

    def _missing(self, factors: dict) -> list[str]:
        return list(factors.get("required_skills", {}).get("missing", []))

    def _preparation(self, factors: dict) -> list[str]:
        tips: list[str] = []
        missing = self._missing(factors)
        if missing:
            tips.append("Gain or highlight experience with: " + ", ".join(missing[:8]) + ".")
        exp = factors.get("experience", {})
        if exp.get("applicable") and not exp.get("determined", True):
            tips.append("State your years of relevant experience clearly on the resume.")
        edu = factors.get("education", {})
        if edu.get("applicable") and not edu.get("determined", True):
            tips.append("Add your education/degree so it can be matched against the requirement.")
        pref = factors.get("preferred_skills", {})
        if pref.get("applicable") and pref.get("missing"):
            tips.append("Nice-to-have skills to consider: " + ", ".join(pref["missing"][:6]) + ".")
        return tips
