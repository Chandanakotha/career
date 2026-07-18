"""Dashboard API routes (Stage 13).

Thin, read-only endpoints over :class:`DashboardService`. Every route is scoped to
the authenticated user, so a user can only ever see their own aggregated data.

  * ``GET /dashboard``               -> full aggregated overview (one call)
  * ``GET /dashboard/stats``         -> statistics cards only
  * ``GET /dashboard/activity``      -> recent activity feed
  * ``GET /dashboard/notifications`` -> notifications + tips
  * ``GET /dashboard/search``        -> global search across the user's data
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.dashboard import (
    ActivityResponse,
    DashboardResponse,
    NotificationsResponse,
    SearchResponse,
    StatsResponse,
)
from app.services.dashboard_service import DashboardService

router = APIRouter()


def get_dashboard_service(db: Session = Depends(get_db)) -> DashboardService:
    return DashboardService(db)


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
):
    """Full dashboard payload: stats, overviews, charts, activity, notifications."""
    return service.overview(current_user.id)


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
):
    return {"stats": service.stats(current_user.id)}


@router.get("/activity", response_model=ActivityResponse)
def get_activity(
    limit: int = Query(12, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
):
    return {"activity": service.activity(current_user.id, limit=limit)}


@router.get("/notifications", response_model=NotificationsResponse)
def get_notifications(
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
):
    return service.notifications(current_user.id)


@router.get("/search", response_model=SearchResponse)
def search_dashboard(
    q: str = Query("", description="Search term (min 2 chars)"),
    current_user: User = Depends(get_current_user),
    service: DashboardService = Depends(get_dashboard_service),
):
    return service.search(current_user.id, q)
