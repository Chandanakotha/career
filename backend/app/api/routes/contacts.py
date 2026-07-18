"""Contact Management API routes (Stage 11).

    POST   /contacts/import   -> import CSV/XLSX (with a duplicate strategy)
    GET    /contacts/export   -> export CSV/XLSX (all, filtered, or selected ids)
    POST   /contacts/bulk     -> bulk delete / status update
    POST   /contacts          -> add a single contact
    GET    /contacts          -> list (search/filter/sort/paginate) + summary
    GET    /contacts/{id}     -> one contact
    PUT    /contacts/{id}     -> update
    DELETE /contacts/{id}     -> delete

All endpoints are scoped to the authenticated user's own contacts.
"""

from __future__ import annotations

import urllib.parse
from datetime import date
from typing import Optional

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status as http_status,
)
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.contact import (
    BulkActionRequest,
    BulkActionResponse,
    ContactCreate,
    ContactListResponse,
    ContactOut,
    ContactUpdate,
    ImportResponse,
    MessageResponse,
)
from app.services.contact_import_service import ContactImportError, ContactImportService
from app.services.contact_service import ContactService
from app.services.resume_service import ResumeServiceError

router = APIRouter()

_MAX_IMPORT_BYTES = 15 * 1024 * 1024  # 15 MB (comfortably fits 10k+ rows)
_IMPORT_ERROR_STATUS = {"unsupported": 400, "empty": 400, "corrupted": 422, "invalid_columns": 400}


def get_contact_service(db: Session = Depends(get_db)) -> ContactService:
    return ContactService(db)


def get_import_service(db: Session = Depends(get_db)) -> ContactImportService:
    return ContactImportService(db)


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


def _parse_ids(ids: Optional[str]) -> Optional[list[int]]:
    if not ids:
        return None
    out = []
    for part in ids.split(","):
        part = part.strip()
        if part.isdigit():
            out.append(int(part))
    return out or None


# ---------------------------------------------------------------------------
# Static routes first (so /import, /export, /bulk aren't captured by /{id})
# ---------------------------------------------------------------------------


@router.post("/import", response_model=ImportResponse)
async def import_contacts(
    file: UploadFile = File(...),
    strategy: str = Form("skip"),
    current_user: User = Depends(get_current_user),
    service: ContactImportService = Depends(get_import_service),
):
    """Import contacts from CSV/XLSX. ``strategy`` handles duplicates: skip|replace|update."""
    import os
    data = await file.read(_MAX_IMPORT_BYTES + 1)
    if len(data) > _MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Import file is too large (max 15 MB).")
    ext = os.path.splitext(file.filename or "")[1].lower().lstrip(".")
    try:
        summary = service.run(current_user.id, data, ext, strategy)
    except ContactImportError as exc:
        raise HTTPException(status_code=_IMPORT_ERROR_STATUS.get(exc.kind, 422), detail=exc.detail)
    msg = (f"Imported {summary['imported']} new, updated {summary['updated'] + summary['replaced']}, "
           f"skipped {summary['duplicates_skipped']} duplicate(s), {summary['invalid_records']} invalid.")
    return ImportResponse(summary=summary, message=msg)


@router.get("/export")
def export_contacts(
    format: str = Query("csv", description="csv | xlsx"),
    ids: Optional[str] = Query(None, description="Comma-separated contact ids (export selected)"),
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    job_title: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    """Export contacts as CSV or XLSX (all, filtered, or a selected id list)."""
    fmt = "xlsx" if format.lower() == "xlsx" else "csv"
    content, media_type, ext = service.export(
        current_user.id, fmt=fmt, ids=_parse_ids(ids), search=search, status=status,
        company=company, job_title=job_title, date_from=date_from, date_to=date_to,
    )
    filename = f"contacts.{ext}"
    quoted = urllib.parse.quote(filename)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"},
    )


@router.post("/bulk", response_model=BulkActionResponse)
def bulk_action(
    payload: BulkActionRequest,
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    """Bulk delete or bulk status update for selected contacts."""
    try:
        if payload.action == "delete":
            affected = service.bulk_delete(current_user.id, payload.ids)
            return BulkActionResponse(affected=affected, message=f"Deleted {affected} contact(s).")
        if payload.action == "status":
            if not payload.status:
                raise HTTPException(status_code=400, detail="A status is required for the status action.")
            affected = service.bulk_update_status(current_user.id, payload.ids, payload.status)
            return BulkActionResponse(affected=affected, message=f"Updated {affected} contact(s).")
    except ResumeServiceError as exc:
        raise _handle(exc)
    raise HTTPException(status_code=400, detail="Unknown bulk action. Use 'delete' or 'status'.")


# ---------------------------------------------------------------------------
# Collection + item routes
# ---------------------------------------------------------------------------


@router.post("", response_model=ContactOut, status_code=http_status.HTTP_201_CREATED)
def create_contact(
    payload: ContactCreate,
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    try:
        return service.create_single(current_user.id, payload.model_dump())
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.get("", response_model=ContactListResponse)
def list_contacts(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None, description="Not Mailed|Mailed|Failed|Invalid Email|All"),
    company: Optional[str] = Query(None),
    job_title: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    sort: str = Query("newest"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    return service.list(
        current_user.id, search=search, status=status, company=company, job_title=job_title,
        date_from=date_from, date_to=date_to, sort=sort, page=page, page_size=page_size,
    )


@router.get("/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: int,
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    try:
        return service.get(current_user.id, contact_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.put("/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: int,
    payload: ContactUpdate,
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    try:
        return service.update(current_user.id, contact_id, payload.model_dump(exclude_unset=True))
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.delete("/{contact_id}", response_model=MessageResponse)
def delete_contact(
    contact_id: int,
    current_user: User = Depends(get_current_user),
    service: ContactService = Depends(get_contact_service),
):
    try:
        service.delete(current_user.id, contact_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return MessageResponse(message="Contact deleted.")
