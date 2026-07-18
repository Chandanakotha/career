"""Pydantic schemas for the JD Matching module (Stage 8)."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class JobPasteRequest(BaseModel):
    """Body for POST /jobs/upload when pasting text (JSON)."""

    jd_text: str = Field(..., min_length=1)
    company_name: Optional[str] = None
    job_title: Optional[str] = None


class JobMatchRequest(BaseModel):
    """Body for POST /jobs/match. Omitting jd_ids matches every JD."""

    jd_ids: Optional[list[int]] = None


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------


class MatchFactor(BaseModel):
    factor: str
    label: str
    weight: int
    determined: bool = True
    percentage: Optional[int] = None
    matched: list[str] = []
    missing: list[str] = []
    note: Optional[str] = None


class MatchBlock(BaseModel):
    match_score: int
    recommendation: Optional[str] = None
    reason: Optional[str] = None
    strengths: list[str] = []
    missing_skills: list[str] = []
    preparation: list[str] = []
    breakdown: list[MatchFactor] = []
    matched_at: Optional[str] = None


class JobListItem(BaseModel):
    id: int
    company_name: str
    job_title: str
    source: str
    file_name: Optional[str] = None
    jd_preview: Optional[str] = None
    created_at: Optional[str] = None
    match: Optional[MatchBlock] = None

    model_config = {"extra": "ignore"}


class JobDetailResponse(BaseModel):
    id: int
    company_name: str
    job_title: str
    source: str
    file_name: Optional[str] = None
    jd_text: str
    created_at: Optional[str] = None
    match: Optional[MatchBlock] = None

    model_config = {"extra": "ignore"}


class JobSummary(BaseModel):
    total_jds: int = 0
    matched_count: int = 0
    highest: Optional[int] = None
    lowest: Optional[int] = None
    average: Optional[int] = None
    recommended_count: int = 0
    not_recommended_count: int = 0


class JobListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    has_active_resume: bool
    active_resume_name: Optional[str] = None
    summary: JobSummary
    jobs: list[JobListItem]


class MatchRunResponse(BaseModel):
    resume_id: int
    resume_name: str
    matched: int
    message: str


class MessageResponse(BaseModel):
    message: str


# ---------------------------------------------------------------------------
# Stage 9 — single-JD analysis + apply
# ---------------------------------------------------------------------------


class MissingRequirements(BaseModel):
    critical: list[str] = []
    optional: list[str] = []


class KeywordComparison(BaseModel):
    matched: list[str] = []
    missing: list[str] = []


class JDSummary(BaseModel):
    role: str
    responsibilities: list[str] = []
    required_technologies: list[str] = []
    preferred_qualifications: list[str] = []


class DecisionBox(BaseModel):
    level: str
    headline: str
    message: str
    primary_reason: Optional[str] = None


class JDAnalysisResponse(BaseModel):
    jd_id: int
    company_name: str
    job_title: str
    source: str
    resume_name: str
    match_score: int
    recommendation: Optional[str] = None
    recommendation_color: str
    last_analyzed_at: Optional[str] = None
    applied: bool
    assessable: bool
    why_score: list[str] = []
    strengths: list[str] = []
    missing: MissingRequirements
    preparation: list[str] = []
    resume_improvements: list[str] = []
    keywords: KeywordComparison
    jd_summary: JDSummary
    decision: DecisionBox
    breakdown: list[MatchFactor] = []

    model_config = {"extra": "ignore"}


class ApplicationResponse(BaseModel):
    id: int
    jd_id: Optional[int] = None
    company_name: str
    job_title: str
    applied_date: Optional[str] = None
    status: str

    model_config = {"from_attributes": True}


class ApplyResponse(BaseModel):
    applied: bool
    application: Optional[ApplicationResponse] = None
    message: str


def _as(model, data: dict[str, Any]):
    return model.model_validate(data)
