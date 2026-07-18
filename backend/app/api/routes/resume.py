"""Resume Management API routes.

All endpoints require an authenticated user and operate only on that user's
resumes (ownership is enforced in the service layer). Routes are thin: they read
the request, delegate to ``ResumeService``, and translate ``ResumeServiceError``
into ``HTTPException``.
"""

from __future__ import annotations

import urllib.parse
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_db, get_current_user
from app.core.config import settings
from app.models.user import User
from app.schemas.resume import (
    MessageResponse,
    ResumeListResponse,
    ResumeResponse,
    ResumeUpdate,
)
from app.repositories.settings_repository import SettingsRepository
from app.services.ats_report_service import ATSReportService
from app.services.resume_service import ResumeService, ResumeServiceError

router = APIRouter()

# Content types used when serving files back to the browser.
_CONTENT_TYPE_BY_EXT = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def get_resume_service(db: Session = Depends(get_db)) -> ResumeService:
    return ResumeService(db)


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


async def _read_capped(file: UploadFile) -> bytes:
    """Read an UploadFile into memory, capped just above the max size.

    Reading one byte past the limit lets the service report "file too large"
    without buffering an unbounded amount of data.
    """
    max_plus_one = settings.MAX_FILE_SIZE + 1
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(1024 * 1024)  # 1 MB at a time
        if not chunk:
            break
        total += len(chunk)
        chunks.append(chunk)
        if total > max_plus_one:
            break
    return b"".join(chunks)


def _content_disposition(resume, inline: bool) -> dict:
    """Build a safe Content-Disposition header for a resume download/preview."""
    disposition = "inline" if inline else "attachment"
    # Present a friendly filename: "<Resume Name>.<ext>".
    download_name = f"{resume.resume_name}.{resume.file_type}"
    quoted = urllib.parse.quote(download_name)
    return {
        "Content-Disposition": f"{disposition}; filename*=UTF-8''{quoted}"
    }


@router.post(
    "/upload",
    response_model=ResumeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    file: UploadFile = File(...),
    resume_name: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    service: ResumeService = Depends(get_resume_service),
):
    """Upload a new resume (PDF or DOCX, max 10 MB).

    Scores the resume straight away when the user has turned on "auto-run ATS
    after upload" (Stage 15). Orchestrated here rather than inside ResumeService,
    which must not depend on the ATS module — ATSReportService already depends on
    it, and the import would be circular.
    """
    data = await _read_capped(file)
    try:
        resume = service.upload(
            user_id=current_user.id,
            filename=file.filename or "",
            content_type=file.content_type,
            data=data,
            resume_name=resume_name,
        )
    except ResumeServiceError as exc:
        raise _handle(exc)

    prefs = SettingsRepository(db).get(current_user.id)
    if prefs is not None and prefs.auto_run_ats:
        try:
            ATSReportService(db).generate(user_id=current_user.id, resume_id=resume.id, force=False)
        except Exception:  # noqa: BLE001 - a failed auto-scan must not fail the upload
            pass
    return resume


@router.get("", response_model=ResumeListResponse)
def list_resumes(
    search: Optional[str] = Query(None, description="Filter by resume name or file type"),
    sort: Optional[str] = Query(
        None, description="newest | oldest | name_az | name_za (defaults to your saved preference)"
    ),
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """List the current user's resumes, optionally filtered by a search term."""
    resumes = service.list_resumes(current_user.id, search=search, sort=sort)
    active = next((r for r in resumes if r.is_active), None)
    return ResumeListResponse(
        total=len(resumes),
        active_resume_id=active.id if active else None,
        resumes=resumes,
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Get metadata for a single resume owned by the current user."""
    try:
        return service.get_or_404(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.put("/{resume_id}", response_model=ResumeResponse)
def rename_resume(
    resume_id: int,
    payload: ResumeUpdate,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Rename a resume."""
    try:
        return service.rename(current_user.id, resume_id, payload.resume_name)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.put("/{resume_id}/file", response_model=ResumeResponse)
async def replace_resume(
    resume_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Replace the file backing an existing resume, keeping its id and name."""
    data = await _read_capped(file)
    try:
        return service.replace(
            user_id=current_user.id,
            resume_id=resume_id,
            filename=file.filename or "",
            content_type=file.content_type,
            data=data,
        )
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.patch("/{resume_id}/active", response_model=ResumeResponse)
def set_active_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Mark a resume as active; all other resumes become inactive."""
    try:
        return service.set_active(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.delete("/{resume_id}", response_model=MessageResponse)
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Delete a resume and its stored file."""
    try:
        service.delete(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return MessageResponse(message="Resume deleted successfully.")


@router.get("/download/{resume_id}")
def download_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Download a resume file as an attachment."""
    try:
        resume, data = service.get_file(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    media_type = _CONTENT_TYPE_BY_EXT.get(resume.file_type, "application/octet-stream")
    return Response(
        content=data,
        media_type=media_type,
        headers=_content_disposition(resume, inline=False),
    )


@router.get("/preview/{resume_id}")
def preview_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ResumeService = Depends(get_resume_service),
):
    """Preview a resume in the browser.

    PDFs are served inline for in-browser viewing. DOCX files cannot be rendered
    natively, so they are returned as an attachment (the frontend shows metadata
    and offers a download instead of converting to PDF).
    """
    try:
        resume, data = service.get_file(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    media_type = _CONTENT_TYPE_BY_EXT.get(resume.file_type, "application/octet-stream")
    inline = resume.file_type == "pdf"
    return Response(
        content=data,
        media_type=media_type,
        headers=_content_disposition(resume, inline=inline),
    )
