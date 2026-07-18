"""Analytics API routes (Stage 14).

Thin, read-only endpoints over :class:`AnalyticsService`. Every route is scoped to
the authenticated user, so a user can only ever see their own analytics. All
routes accept the same optional filter query params (date range, company, job
title, status, match/ATS floors, email status) so one filter set updates every
section consistently.

  * ``GET /analytics``               -> full analytics payload (one call)
  * ``GET /analytics/ats``           -> ATS analytics section
  * ``GET /analytics/jobs``          -> JD match analytics section
  * ``GET /analytics/applications``  -> application analytics section
  * ``GET /analytics/emails``        -> cold email analytics section
  * ``GET /analytics/trends``        -> time-bucketed trends (period switch)
  * ``GET /analytics/insights``      -> insights + recommendations
  * ``GET /analytics/export``        -> download analytics (csv/xlsx/pdf)
"""

from __future__ import annotations

from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.analytics import (
    AnalyticsResponse,
    InsightsResponse,
    SectionResponse,
    TrendsResponse,
)
from app.services.analytics.analytics_service import AnalyticsService
from app.services.analytics.export_service import FORMATS
from app.services.analytics.filters import AnalyticsFilters
from app.services.analytics.trend_service import DEFAULT_PERIOD
from app.services.resume_service import ResumeServiceError

router = APIRouter()


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(db)


def get_filters(
    start_date: Optional[str] = Query(None, description="ISO date (inclusive lower bound)"),
    end_date: Optional[str] = Query(None, description="ISO date (inclusive upper bound)"),
    company: Optional[str] = Query(None),
    job_title: Optional[str] = Query(None),
    status: Optional[str] = Query(None, description="Application status or status group"),
    min_match: Optional[int] = Query(None, ge=0, le=100, description="JD match score floor"),
    min_ats: Optional[int] = Query(None, ge=0, le=100, description="ATS score floor"),
    email_status: Optional[str] = Query(None),
) -> AnalyticsFilters:
    try:
        return AnalyticsFilters.from_query(
            start_date=start_date, end_date=end_date, company=company,
            job_title=job_title, status=status, min_match=min_match,
            min_ats=min_ats, email_status=email_status,
        )
    except ResumeServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)


@router.get("", response_model=AnalyticsResponse)
def get_analytics(
    period: str = Query(DEFAULT_PERIOD),
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    """Full analytics payload: sections, performance, trends, insights, comparison."""
    return service.overview(current_user.id, filters, period=period)


@router.get("/ats", response_model=SectionResponse)
def get_ats_analytics(
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return {"section": service.ats(current_user.id, filters), "filters": filters.as_dict()}


@router.get("/jobs", response_model=SectionResponse)
def get_jobs_analytics(
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return {"section": service.jobs(current_user.id, filters), "filters": filters.as_dict()}


@router.get("/applications", response_model=SectionResponse)
def get_application_analytics(
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return {"section": service.applications(current_user.id, filters), "filters": filters.as_dict()}


@router.get("/emails", response_model=SectionResponse)
def get_email_analytics(
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return {"section": service.emails(current_user.id, filters), "filters": filters.as_dict()}


@router.get("/trends", response_model=TrendsResponse)
def get_trends(
    period: str = Query(DEFAULT_PERIOD, description="daily | weekly | monthly | yearly"),
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return {"trends": service.trends_section(current_user.id, filters, period), "filters": filters.as_dict()}


@router.get("/insights", response_model=InsightsResponse)
def get_insights(
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return service.insights(current_user.id, filters)


@router.get("/export")
def export_analytics(
    format: str = Query("pdf", description="csv | xlsx | pdf"),
    filters: AnalyticsFilters = Depends(get_filters),
    current_user: User = Depends(get_current_user),
    service: AnalyticsService = Depends(get_analytics_service),
):
    """Download the analytics report as CSV, Excel or PDF."""
    fmt = (format or "pdf").lower()
    if fmt not in FORMATS:
        raise HTTPException(status_code=400, detail=f"Unsupported format '{format}'. Use csv, xlsx or pdf.")
    try:
        content, media_type, ext = service.export(current_user.id, filters, fmt)
    except ResumeServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail)
    except Exception:  # export must fail cleanly, never leak a 500 stack trace.
        raise HTTPException(status_code=500, detail="Export failed. Please try again.")
    filename = quote(f"career-analytics.{ext}")
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )
