"""ATS Compatibility API routes (Stage 6 analysis + Stage 7 scoring).

All endpoints are scoped to the authenticated user's own resumes. Routes stay
thin: they delegate to the service layer and translate ``ResumeServiceError`` into
``HTTPException``.

    POST /ats/analyze                     -> Stage 6 compatibility report (no score)
    POST /ats/score                       -> generate + store a scored report
    GET  /ats/report/{resume_id}          -> latest scored report for a resume
    GET  /ats/report/{resume_id}/pdf      -> latest scored report as a PDF download
    GET  /ats/history/{resume_id}         -> history of scored reports (summaries)
    GET  /ats/history/report/{report_id}  -> one historical scored report
    GET  /ats/history/report/{report_id}/pdf -> one historical report as PDF
"""

from __future__ import annotations

import urllib.parse

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.ats import (
    ATSAnalyzeRequest,
    ATSHistoryResponse,
    ATSReportResponse,
    ATSScoreReportResponse,
    ATSScoreRequest,
)
from app.services.ats_report_service import ATSReportService
from app.services.ats_service import ATSService
from app.services.resume_service import ResumeServiceError
from app.utils.ats_pdf import build_report_pdf

router = APIRouter()


def get_ats_service(db: Session = Depends(get_db)) -> ATSService:
    return ATSService(db)


def get_report_service(db: Session = Depends(get_db)) -> ATSReportService:
    return ATSReportService(db)


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


def _pdf_response(report: dict) -> Response:
    pdf = build_report_pdf(report)
    name = report.get("resume_name") or "resume"
    filename = f"ATS Report - {name}.pdf"
    quoted = urllib.parse.quote(filename)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"},
    )


# ---------------------------------------------------------------------------
# Stage 6 — compatibility analysis (no score)
# ---------------------------------------------------------------------------


@router.post("/analyze", response_model=ATSReportResponse)
def analyze_resume(
    payload: ATSAnalyzeRequest | None = None,
    current_user: User = Depends(get_current_user),
    service: ATSService = Depends(get_ats_service),
):
    """Run ATS compatibility checks. Uses the active resume when none is given."""
    payload = payload or ATSAnalyzeRequest()
    try:
        return service.analyze(
            user_id=current_user.id, resume_id=payload.resume_id, force=payload.force
        )
    except ResumeServiceError as exc:
        raise _handle(exc)


# ---------------------------------------------------------------------------
# Stage 7 — scoring + report
# ---------------------------------------------------------------------------


@router.post("/score", response_model=ATSScoreReportResponse)
def score_resume(
    payload: ATSScoreRequest | None = None,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """Generate (and store) a scored ATS report for a resume.

    Reuses the active resume when no id is given, and reuses parsed data / an
    existing up-to-date report unless ``force`` is set.
    """
    payload = payload or ATSScoreRequest()
    try:
        return service.generate(
            user_id=current_user.id, resume_id=payload.resume_id, force=payload.force
        )
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.get("/report/{resume_id}", response_model=ATSScoreReportResponse)
def get_latest_report(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """Return the most recent scored ATS report for one of the user's resumes."""
    try:
        return service.get_latest(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.get("/report/{resume_id}/pdf")
def download_latest_report_pdf(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """Download the latest scored report for a resume as a PDF."""
    try:
        report = service.get_latest(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return _pdf_response(report)


@router.get("/history/{resume_id}", response_model=ATSHistoryResponse)
def get_history(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """List all past scored reports for a resume (newest first)."""
    try:
        reports = service.list_history(current_user.id, resume_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return ATSHistoryResponse(resume_id=resume_id, total=len(reports), reports=reports)


@router.get("/history/report/{report_id}", response_model=ATSScoreReportResponse)
def get_history_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """Return one historical scored report by its id."""
    try:
        return service.get_by_id(current_user.id, report_id)
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.get("/history/report/{report_id}/pdf")
def download_history_report_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    service: ATSReportService = Depends(get_report_service),
):
    """Download a specific historical scored report as a PDF."""
    try:
        report = service.get_by_id(current_user.id, report_id)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return _pdf_response(report)
