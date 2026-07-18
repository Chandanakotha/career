"""Application Tracker API routes (Stage 10).

    GET    /applications              -> list (search/filter/sort/paginate) + summary
    GET    /applications/search       -> search shortcut (?q=)
    GET    /applications/{id}          -> one application
    PUT    /applications/{id}          -> update editable fields (link, notes, status, ...)
    PATCH  /applications/{id}/status   -> update status only
    DELETE /applications/{id}          -> delete

Applications are created automatically via Stage 9 "Mark as Applied" — there is no
manual create endpoint, which keeps entries duplicate-free. All endpoints are
scoped to the authenticated user.
"""

from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.application import (
    ApplicationListResponse,
    ApplicationOut,
    ApplicationUpdate,
    MessageResponse,
    StatusUpdateRequest,
)
from app.services.application_service import ApplicationService
from app.services.resume_service import ResumeServiceError
from app.services.settings.preference_service import PreferenceService

router = APIRouter()


def get_application_service(db: Session = Depends(get_db)) -> ApplicationService:
    return ApplicationService(db)


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


def _list(service, user_id, **kwargs) -> ApplicationListResponse:
    return service.list(user_id, **kwargs)


@router.get("", response_model=ApplicationListResponse)
def list_applications(
    search: Optional[str] = Query(None, description="Search company, title, status or date"),
    status: Optional[str] = Query(None, description="Filter group: Applied|Waiting|Assessment|Interview|Offer|Selected|Rejected|Withdrawn|On Hold|All"),
    company: Optional[str] = Query(None),
    job_title: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    sort: Optional[str] = Query(None, description="Defaults to your saved sort preference"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: ApplicationService = Depends(get_application_service),
):
    """List the user's applications with server-side search/filter/sort/pagination.

    An omitted sort/status falls back to the user's Stage 15 defaults; sending
    either explicitly (including ``status=All``) overrides the preference.
    """
    defaults = PreferenceService(db).application_defaults(current_user.id)
    return _list(
        service, current_user.id, search=search,
        status_group=status if status is not None else defaults["filter"],
        company=company,
        job_title=job_title, date_from=date_from, date_to=date_to,
        sort=sort if sort is not None else defaults["sort"],
        page=page, page_size=page_size,
    )


@router.get("/search", response_model=ApplicationListResponse)
def search_applications(
    q: Optional[str] = Query(None, description="Search term"),
    sort: str = Query("newest"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    """Search shortcut — same shape as the list endpoint, filtered by ``q``."""
    return _list(service, current_user.id, search=q, sort=sort, page=page, page_size=page_size)


@router.get("/{app_id}", response_model=ApplicationOut)
def get_application(
    app_id: int,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    try:
        return service.get(current_user.id, app_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.put("/{app_id}", response_model=ApplicationOut)
def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    """Update editable fields (status, job link, notes, company, title)."""
    try:
        return service.update(current_user.id, app_id, payload.model_dump(exclude_unset=True))
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.patch("/{app_id}/status", response_model=ApplicationOut)
def update_status(
    app_id: int,
    payload: StatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    try:
        return service.update_status(current_user.id, app_id, payload.status)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.delete("/{app_id}", response_model=MessageResponse)
def delete_application(
    app_id: int,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    try:
        service.delete(current_user.id, app_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return MessageResponse(message="Application deleted.")
