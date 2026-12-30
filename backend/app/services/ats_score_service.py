"""ATS Score Service.

Turns a ATS analysis compatibility report (categorised checks, no score) into a
weighted ATS **compatibility** score between 0 and 100, plus a category-wise
breakdown, strengths, critical issues and recommendations.

Design rules honoured here:

  * **Scoring is independent of parsing.** This service only consumes the
    structured checks produced by :class:`ATSValidationService`; it never touches
    a file. Scoring can be re-run on cached analysis without re-parsing.
  * **Compatibility only.** Weights reflect how well a resume *parses through an
    ATS* — never skills, experience, education or job-description relevance.
  * **No hardcoded magic.** Category weights and per-status credit live in the
    ``SCORING_CONFIG`` / ``STATUS_CREDIT`` tables and are easy to tune.

Every ATS analysis check contributes to exactly one scoring category (informational
metadata checks are excluded). The final score is normalised over the categories
that are actually present, so it is always in ``[0, 100]``.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Optional

from app.models.resume import Resume

# ---------------------------------------------------------------------------
# Configuration (weights + credit). Tunable in one place.
# ---------------------------------------------------------------------------

# Each scoring category and its weight. Weights sum to 100 but the final score is
# normalised over *present* categories, so the total is robust to missing checks.
SCORING_CONFIG: dict[str, int] = {
    "File Format": 5,
    "Text Extraction": 12,
    "Contact Information": 15,
    "Section Detection": 18,
    "Resume Structure": 10,
    "Formatting": 12,
    "Readability": 8,
    "Hyperlinks": 5,
    "Bullet Formatting": 4,
    "Date Consistency": 4,
    "Special Characters": 3,
    "Encoding": 4,
}

# How much of a check's weight is earned per outcome. Informational checks are
# excluded from scoring entirely.
STATUS_CREDIT: dict[str, float] = {
    "passed": 1.0,
    "warning": 0.5,
    "failed": 0.0,
}

# Maps a ATS analysis check id to a scoring category. Section checks share a prefix and
# are handled dynamically in :func:`_category_for`.
CHECK_CATEGORY: dict[str, str] = {
    "file_format": "File Format",
    "text_extractable": "Text Extraction",
    "text_image_only": "Text Extraction",
    "text_encrypted": "Text Extraction",
    "text_encoding": "Encoding",
    "special_characters": "Special Characters",
    "contact_name": "Contact Information",
    "contact_email": "Contact Information",
    "contact_phone": "Contact Information",
    "contact_linkedin": "Contact Information",
    "contact_github": "Contact Information",
    "contact_portfolio": "Contact Information",
    "hyperlink_format": "Hyperlinks",
    "sections_duplicate": "Resume Structure",
    "sections_empty": "Resume Structure",
    "headings_unusual": "Resume Structure",
    "layout_columns": "Formatting",
    "layout_tables": "Formatting",
    "layout_images": "Formatting",
    "layout_icons": "Formatting",
    "layout_header_footer": "Formatting",
    "layout_fonts": "Readability",
    "layout_whitespace": "Readability",
    "content_bullets": "Bullet Formatting",
    "content_dates": "Date Consistency",
}

# Checks whose failure critically breaks ATS parsing (highlighted separately).
CRITICAL_CHECK_IDS = {
    "text_image_only",
    "text_encrypted",
    "text_extractable",
    "contact_email",
    "file_format",
}

# Score bands -> (grade, colour key, interpretation). Colour keys map to the
# frontend theme (green / light-green / yellow / orange / red).
SCORE_BANDS = [
    (90, "Excellent", "green", "Excellent ATS Compatibility"),
    (80, "Very Good", "light-green", "Very Good ATS Compatibility"),
    (70, "Good", "yellow", "Good ATS Compatibility"),
    (60, "Needs Improvement", "orange", "Needs Improvement"),
    (0, "Poor", "red", "Poor ATS Compatibility"),
]


def _category_for(check: dict) -> Optional[str]:
    """Return the scoring category for a check, or None if it doesn't score."""
    if check.get("status") == "information":
        return None
    check_id = check.get("id", "")
    if check_id.startswith("section_"):  # section_experience, section_skills, ...
        return "Section Detection"
    return CHECK_CATEGORY.get(check_id)


def grade_for_score(score: int) -> tuple[str, str, str]:
    """Return ``(grade, colour, interpretation)`` for a 0-100 score."""
    for threshold, grade, colour, interpretation in SCORE_BANDS:
        if score >= threshold:
            return grade, colour, interpretation
    return "Poor", "red", "Poor ATS Compatibility"


class ATSScoreService:
    """Computes a weighted ATS compatibility score from a ATS analysis report."""

    def __init__(self, config: Optional[dict[str, int]] = None) -> None:
        self.config = config or SCORING_CONFIG

    # ------------------------------------------------------------------
    def score(self, compatibility_report: dict) -> dict:
        """Return the scoring block (score, grade, breakdown, categorised lists).

        The returned dict is merged onto the compatibility report by
        :class:`ATSReportService` to form the final scored report.
        """
        checks = compatibility_report.get("checks", [])
        breakdown = self._breakdown(checks)
        score = self._overall_score(breakdown)
        grade, colour, interpretation = grade_for_score(score)

        buckets = self._bucket_checks(checks)
        return {
            "score": score,
            "grade": grade,
            "grade_color": colour,
            "interpretation": interpretation,
            "breakdown": breakdown,
            "strengths": self._strengths(buckets["passed"]),
            "passed_checks": buckets["passed"],
            "warnings": buckets["warning"],
            "critical_issues": buckets["critical"],
            "failures": buckets["failed"],
            "recommendations": self._recommendations(buckets["warning"], buckets["failed"]),
        }

    def unscorable(self, reason: str) -> dict:
        """Scoring block for a resume that could not be analysed at all
        (encrypted / corrupted / unreadable). Score is 0 with a single critical
        issue explaining why."""
        grade, colour, interpretation = grade_for_score(0)
        critical = {
            "id": "analysis_failed",
            "group": "Text Extraction",
            "title": "Resume could not be analysed",
            "status": "failed",
            "detail": reason,
            "issue": reason,
            "reason": "The resume file could not be read, so ATS systems cannot parse it either.",
            "fix": "Upload an unlocked, text-based PDF or DOCX and try again.",
        }
        return {
            "score": 0,
            "grade": grade,
            "grade_color": colour,
            "interpretation": interpretation,
            "breakdown": [],
            "strengths": [],
            "passed_checks": [],
            "warnings": [],
            "critical_issues": [critical],
            "failures": [critical],
            "recommendations": self._recommendations([], [critical]),
        }

    # ------------------------------------------------------------------
    def _breakdown(self, checks: list[dict]) -> list[dict]:
        """Category-wise earned/weight scores, ordered by the config."""
        credit_sum: dict[str, float] = defaultdict(float)
        count: dict[str, int] = defaultdict(int)
        for check in checks:
            category = _category_for(check)
            if category is None:
                continue
            credit = STATUS_CREDIT.get(check["status"])
            if credit is None:
                continue
            credit_sum[category] += credit
            count[category] += 1

        breakdown: list[dict] = []
        for category, weight in self.config.items():
            n = count.get(category, 0)
            if n == 0:
                continue  # no checks in this category for this resume
            ratio = credit_sum[category] / n
            earned = round(weight * ratio, 1)
            percentage = round(ratio * 100)
            breakdown.append({
                "category": category,
                "earned": earned,
                "weight": weight,
                "max": weight,
                "percentage": percentage,
                "status": _band(percentage),
            })
        return breakdown

    def _overall_score(self, breakdown: list[dict]) -> int:
        """Normalise earned points over the weight of present categories."""
        if not breakdown:
            return 0
        total_weight = sum(b["weight"] for b in breakdown)
        earned = sum(b["earned"] for b in breakdown)
        if total_weight <= 0:
            return 0
        return max(0, min(100, round(100 * earned / total_weight)))

    def _bucket_checks(self, checks: list[dict]) -> dict:
        passed, warning, failed, critical = [], [], [], []
        for check in checks:
            status = check.get("status")
            if status == "passed":
                passed.append(check)
            elif status == "warning":
                warning.append(check)
            elif status == "failed":
                (critical if check.get("id") in CRITICAL_CHECK_IDS else failed).append(check)
        # Critical issues are also failures, but shown separately; keep failed list
        # to the non-critical failures so recommendations don't duplicate.
        return {"passed": passed, "warning": warning, "failed": failed, "critical": critical}

    def _strengths(self, passed: list[dict]) -> list[dict]:
        """Concise ATS-friendly highlights from passing checks."""
        return [{"title": c["title"], "detail": c["detail"]} for c in passed]

    def _recommendations(self, warnings: list[dict], failures: list[dict]) -> list[dict]:
        """Actionable recommendations for every warning and failure.

        Failures are listed first (more severe) and de-duplicated by id.
        """
        recs: list[dict] = []
        seen: set[str] = set()
        for check in list(failures) + list(warnings):
            cid = check.get("id")
            if cid in seen:
                continue
            seen.add(cid)
            if not (check.get("issue") or check.get("reason") or check.get("fix")):
                continue
            recs.append({
                "id": cid,
                "title": check.get("title"),
                "issue": check.get("issue"),
                "reason": check.get("reason"),
                "fix": check.get("fix"),
                "severity": "failed" if check.get("status") == "failed" else "warning",
            })
        return recs


def _band(percentage: int) -> str:
    """Coarse status band for a category percentage (drives breakdown colour)."""
    if percentage >= 90:
        return "excellent"
    if percentage >= 70:
        return "good"
    if percentage >= 50:
        return "fair"
    return "poor"
