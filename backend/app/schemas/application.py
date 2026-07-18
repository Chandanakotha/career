"""Pydantic schemas for the Application Tracker (Stage 10)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.utils.application_status import STATUSES


class ApplicationOut(BaseModel):
    id: int
    jd_id: Optional[int] = None
    company_name: str
    job_title: str
    applied_date: Optional[str] = None
    status: str
    job_link: Optional[str] = None
    notes: Optional[str] = None
    match_score: Optional[int] = None
    recommendation: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = {"extra": "ignore"}


class ApplicationSummary(BaseModel):
    total: int = 0
    waiting: int = 0
    interviews: int = 0
    offers: int = 0
    selected: int = 0
    rejected: int = 0
    response_rate: int = 0


class ApplicationListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    statuses: list[str] = STATUSES
    summary: ApplicationSummary
    applications: list[ApplicationOut]


class ApplicationUpdate(BaseModel):
    """Editable fields. Any subset may be provided."""

    status: Optional[str] = None
    job_link: Optional[str] = Field(None, max_length=1000)
    notes: Optional[str] = None
    company_name: Optional[str] = Field(None, max_length=150)
    job_title: Optional[str] = Field(None, max_length=150)


class StatusUpdateRequest(BaseModel):
    status: str


class MessageResponse(BaseModel):
    message: str
