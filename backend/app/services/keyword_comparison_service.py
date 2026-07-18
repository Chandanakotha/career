"""Keyword Comparison Service (Stage 9).

Explicit, literal comparison of JD keywords against the resume — no semantic
guessing. It can either recompute from raw text or, to reuse Stage 8 work,
extract the already-computed keyword evidence from a stored match breakdown.
"""

from __future__ import annotations

from app.utils import skills as skl


class KeywordComparisonService:
    def compare(self, jd_keywords: list[str], resume_text: str) -> dict:
        """Return {matched, missing} — keywords present/absent in the resume."""
        low = (resume_text or "").lower()
        matched = [k for k in jd_keywords if skl._contains(low, k)]
        missing = [k for k in jd_keywords if k not in matched]
        return {"matched": matched, "missing": missing}

    def from_breakdown(self, breakdown: list[dict]) -> dict:
        """Reuse the keyword factor already computed during matching (no reparse)."""
        for factor in breakdown or []:
            if factor.get("factor") == "keywords":
                return {
                    "matched": list(factor.get("matched", [])),
                    "missing": list(factor.get("missing", [])),
                }
        return {"matched": [], "missing": []}
