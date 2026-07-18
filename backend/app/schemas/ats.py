"""Pydantic schemas for the ATS Compatibility module (Stage 6).

The report is intentionally returned as a fully structured, self-describing JSON
document. No score fields exist anywhere in this schema — scoring is Stage 7.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class ATSAnalyzeRequest(BaseModel):
    """Body for POST /ats/analyze.

    ``resume_id`` is optional — when omitted the user's active resume is analysed.
    ``force`` re-parses even if a cached report exists (default True).
    """

    resume_id: Optional[int] = None
    force: bool = True


class ATSCheck(BaseModel):
    """A single compatibility check placed in one of four UI categories."""

    id: str
    group: str
    title: str
    status: str = Field(..., description="passed | warning | failed | information")
    detail: str
    issue: Optional[str] = None
    reason: Optional[str] = None
    fix: Optional[str] = None


class ATSSummary(BaseModel):
    passed: int = 0
    warning: int = 0
    failed: int = 0
    information: int = 0
    total: int = 0


class ATSExtracted(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    sections_found: list[str] = []
    sections_missing: list[str] = []
    word_count: int = 0
    page_count: int = 0


class ATSReportResponse(BaseModel):
    """Full structured ATS compatibility report (no score)."""

    resume_id: int
    resume_name: str
    file_name: str
    file_type: str
    analyzed_at: Optional[str] = None
    summary: ATSSummary
    extracted: ATSExtracted
    group_order: list[str]
    checks: list[ATSCheck]

    model_config = {"extra": "ignore"}


# Allow forward-compatible extra keys when constructing from a stored dict.
def report_from_dict(data: dict[str, Any]) -> ATSReportResponse:
    return ATSReportResponse.model_validate(data)


# ---------------------------------------------------------------------------
# Stage 7 — scoring & scored report
# ---------------------------------------------------------------------------


class ATSScoreRequest(BaseModel):
    """Body for POST /ats/score.

    ``resume_id`` is optional — when omitted the user's active resume is scored.
    ``force`` regenerates even if an up-to-date report already exists.
    """

    resume_id: Optional[int] = None
    force: bool = False


class ATSCategoryScore(BaseModel):
    category: str
    earned: float
    weight: float
    max: float
    percentage: int
    status: str


class ATSStrength(BaseModel):
    title: str
    detail: str


class ATSRecommendation(BaseModel):
    id: Optional[str] = None
    title: Optional[str] = None
    issue: Optional[str] = None
    reason: Optional[str] = None
    fix: Optional[str] = None
    severity: str = "warning"


class ATSScoreReportResponse(BaseModel):
    """A full scored ATS report (Stage 7). Superset of the compatibility report."""

    report_id: Optional[int] = None
    resume_id: int
    resume_name: str
    file_name: str
    file_type: str
    generated_at: Optional[str] = None

    score: int
    grade: str
    grade_color: str
    interpretation: str

    summary: ATSSummary
    breakdown: list[ATSCategoryScore] = []
    strengths: list[ATSStrength] = []
    passed_checks: list[ATSCheck] = []
    warnings: list[ATSCheck] = []
    critical_issues: list[ATSCheck] = []
    failures: list[ATSCheck] = []
    recommendations: list[ATSRecommendation] = []

    # Underlying Stage 6 data (kept for the detailed view / reuse).
    extracted: ATSExtracted = ATSExtracted()
    group_order: list[str] = []
    checks: list[ATSCheck] = []

    model_config = {"extra": "ignore"}


class ATSHistoryItem(BaseModel):
    """One entry in a resume's ATS report history."""

    report_id: int
    resume_id: int
    score: int
    grade: str
    grade_color: Optional[str] = None
    generated_at: Optional[str] = None
    summary: Optional[ATSSummary] = None


class ATSHistoryResponse(BaseModel):
    resume_id: int
    total: int
    reports: list[ATSHistoryItem] = []
