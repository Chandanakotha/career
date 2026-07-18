"""JD Matching API routes (Stage 8).

    POST   /jobs/upload   -> store a JD (pasted text or an uploaded TXT/PDF/DOCX)
    POST   /jobs/match    -> match the active resume against all (or given) JDs
    GET    /jobs          -> list JDs (+ match vs active resume): search/sort/filter/paginate
    GET    /jobs/{id}     -> one JD with its match
    DELETE /jobs/{id}     -> delete a JD

All endpoints are scoped to the authenticated user's own data.
"""

from __future__ import annotations

from typing import Optional

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status,
)
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.job import (
    ApplicationResponse,
    ApplyResponse,
    JDAnalysisResponse,
    JobDetailResponse,
    JobListResponse,
    JobMatchRequest,
    MatchRunResponse,
    MessageResponse,
)
from app.services.application_service import ApplicationService
from app.services.jd_analysis_service import JDAnalysisService
from app.services.job_service import JobService
from app.services.resume_matcher_service import ResumeMatcherService
from app.services.resume_service import ResumeServiceError

router = APIRouter()

# JD files are small; cap the upload to keep memory bounded.
_MAX_JD_BYTES = 5 * 1024 * 1024


def get_job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(db)


def get_matcher(db: Session = Depends(get_db)) -> ResumeMatcherService:
    return ResumeMatcherService(db)


def get_analysis_service(db: Session = Depends(get_db)) -> JDAnalysisService:
    return JDAnalysisService(db)


def get_application_service(db: Session = Depends(get_db)) -> ApplicationService:
    return ApplicationService(db)


def _application_out(app) -> ApplicationResponse:
    return ApplicationResponse(
        id=app.id,
        jd_id=app.jd_id,
        company_name=app.company_name,
        job_title=app.job_title,
        applied_date=app.applied_date.isoformat() if app.applied_date else None,
        status=app.status,
    )


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


async def _read_capped(file: UploadFile) -> bytes:
    data = await file.read(_MAX_JD_BYTES + 1)
    if len(data) > _MAX_JD_BYTES:
        raise HTTPException(status_code=413, detail="Job description file is too large (max 5 MB).")
    return data


@router.post("/upload", response_model=JobDetailResponse, status_code=status.HTTP_201_CREATED)
async def upload_job(
    file: Optional[UploadFile] = File(None),
    jd_text: Optional[str] = Form(None),
    company_name: Optional[str] = Form(None),
    job_title: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    service: JobService = Depends(get_job_service),
):
    """Store a job description from an uploaded file or pasted text."""
    try:
        if file is not None and file.filename:
            data = await _read_capped(file)
            jd = service.upload_file(
                current_user.id, file.filename, data, company_name, job_title
            )
        elif jd_text and jd_text.strip():
            jd = service.upload_paste(current_user.id, jd_text, company_name, job_title)
        else:
            raise HTTPException(status_code=400, detail="Provide a job description file or text.")
    except ResumeServiceError as exc:
        raise _handle(exc)
    return service.get(current_user.id, jd.id)


@router.post("/match", response_model=MatchRunResponse)
def match_jobs(
    payload: JobMatchRequest | None = None,
    current_user: User = Depends(get_current_user),
    matcher: ResumeMatcherService = Depends(get_matcher),
):
    """Match the active resume against all (or the specified) job descriptions."""
    payload = payload or JobMatchRequest()
    try:
        result = matcher.match_all(current_user.id, jd_ids=payload.jd_ids)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return MatchRunResponse(
        resume_id=result["resume_id"],
        resume_name=result["resume_name"],
        matched=result["matched"],
        message=f"Matched your active resume against {result['matched']} job description(s).",
    )


@router.get("", response_model=JobListResponse)
def list_jobs(
    search: Optional[str] = Query(None, description="Search company, title or keyword"),
    sort: str = Query("newest", description="score_desc | score_asc | newest | oldest | company | title"),
    filter: Optional[str] = Query(None, description="90 | 80 | 70 | 60 | below60 | recommended | not_recommended"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: JobService = Depends(get_job_service),
):
    """List job descriptions with their match against the active resume."""
    return service.list_jobs(
        current_user.id, search=search, sort=sort, score_filter=filter,
        page=page, page_size=page_size,
    )


@router.get("/{jd_id}", response_model=JobDetailResponse)
def get_job(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    service: JobService = Depends(get_job_service),
):
    """Get a single job description with its match."""
    try:
        return service.get(current_user.id, jd_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.delete("/{jd_id}", response_model=MessageResponse)
def delete_job(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    service: JobService = Depends(get_job_service),
):
    """Delete a job description (and its matches)."""
    try:
        service.delete(current_user.id, jd_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return MessageResponse(message="Job description deleted.")


# ---------------------------------------------------------------------------
# Stage 9 — single-JD analysis + apply
# ---------------------------------------------------------------------------


@router.get("/{jd_id}/analysis", response_model=JDAnalysisResponse)
def get_job_analysis(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    service: JDAnalysisService = Depends(get_analysis_service),
):
    """Detailed, evidence-based analysis of one JD vs the active resume."""
    try:
        return service.analyze(current_user.id, jd_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.post("/{jd_id}/apply", response_model=ApplyResponse)
def mark_applied(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    """Mark a JD as applied (creates an application record; idempotent)."""
    try:
        app = service.mark_applied(current_user.id, jd_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return ApplyResponse(
        applied=True,
        application=_application_out(app),
        message="Marked as applied.",
    )


@router.delete("/{jd_id}/apply", response_model=ApplyResponse)
def unmark_applied(
    jd_id: int,
    current_user: User = Depends(get_current_user),
    service: ApplicationService = Depends(get_application_service),
):
    """Remove the application record for a JD (unmark applied)."""
    try:
        service.unmark_applied(current_user.id, jd_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return ApplyResponse(applied=False, application=None, message="Application removed.")
