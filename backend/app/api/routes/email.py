"""Cold Email Campaign API routes (Stage 12).

    GET  /email/template   PUT /email/template   GET /email/template/preview
    GET  /email/status
    POST /email/send   POST /email/schedule
    POST /email/pause  POST /email/resume  POST /email/stop
    POST /email/retry  POST /email/clear
    GET  /email/history  GET /email/logs

All endpoints are scoped to the authenticated user (own template, contacts,
campaigns, history and logs).
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.email import (
    CampaignHistoryResponse,
    ControlResponse,
    EmailLogsResponse,
    GmailStatus,
    RetryRequest,
    SchedulerConfig,
    SchedulerUpdate,
    SendRequest,
    SendResponse,
    StatusResponse,
    TemplatePreview,
    TemplateResponse,
    TemplateUpdate,
)
from app.services.campaign_service import CampaignService
from app.services.email_dispatch_service import EmailDispatchService
from app.services.email_logging_service import EmailLoggingService
from app.services.email_template_service import EmailTemplateService
from app.services.gmail_oauth_service import GmailOAuthService
from app.services.resume_service import ResumeServiceError
from app.services.retry_service import RetryService
from app.services.scheduler_service import SchedulerService

router = APIRouter()


def _handle(exc: ResumeServiceError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.detail)


# ---------------------------------------------------------------------------
# Template
# ---------------------------------------------------------------------------


@router.get("/template", response_model=TemplateResponse)
def get_template(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EmailTemplateService(db).get_or_empty(current_user.id)


@router.put("/template", response_model=TemplateResponse)
def update_template(
    payload: TemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return EmailTemplateService(db).save(
            current_user.id, payload.subject, payload.body, payload.signature
        )
    except ResumeServiceError as exc:
        raise _handle(exc)


@router.get("/template/preview", response_model=TemplatePreview)
def preview_template(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EmailTemplateService(db).preview(current_user.id)


# ---------------------------------------------------------------------------
# Status + scheduler
# ---------------------------------------------------------------------------


@router.get("/status", response_model=StatusResponse)
def get_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    templates = EmailTemplateService(db)
    return StatusResponse(
        template_exists=templates.get(current_user.id) is not None,
        progress=CampaignService(db).progress(current_user.id),
        scheduler=SchedulerService(db).get_config(current_user.id),
        provider=EmailDispatchService().provider_name,
        gmail=GmailStatus(**GmailOAuthService(db).status(current_user.id)),
    )


@router.post("/schedule", response_model=SchedulerConfig)
def update_schedule(
    payload: SchedulerUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return SchedulerService(db).update_config(
            current_user.id,
            enabled=payload.scheduler_enabled,
            send_time=payload.send_time,
            timezone=payload.timezone,
            daily_limit=payload.daily_limit,
        )
    except ResumeServiceError as exc:
        raise _handle(exc)


# ---------------------------------------------------------------------------
# Sending + control
# ---------------------------------------------------------------------------


@router.post("/send", response_model=SendResponse)
def send_now(
    payload: SendRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send to eligible Not-Mailed contacts via the user's connected Gmail.

    Capped by the remaining daily limit and, if provided, ``limit`` (the
    "number of emails to send" chosen on the bulk-send screen). Blocks with a
    400 if Gmail is not connected.
    """
    payload = payload or SendRequest()
    try:
        result = CampaignService(db).send_now(current_user.id, max_emails=payload.limit)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return SendResponse(**result)


@router.post("/pause", response_model=ControlResponse)
def pause(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ControlResponse(**CampaignService(db).pause(current_user.id))


@router.post("/resume", response_model=ControlResponse)
def resume(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ControlResponse(**CampaignService(db).resume(current_user.id))


@router.post("/stop", response_model=ControlResponse)
def stop(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ControlResponse(**CampaignService(db).stop(current_user.id))


@router.post("/retry", response_model=SendResponse)
def retry(
    payload: RetryRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = payload or RetryRequest()
    try:
        result = RetryService(db).retry(current_user.id, mode=payload.mode, ids=payload.ids)
    except ResumeServiceError as exc:
        raise _handle(exc)
    return SendResponse(
        campaign_id=result.get("campaign_id"),
        queued=result.get("retried", 0),
        sent=result.get("sent", 0),
        failed=result.get("failed", 0),
        attempted=result.get("attempted", 0),
        message=result.get("message", ""),
    )


@router.post("/clear", response_model=ControlResponse)
def clear_marks(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ControlResponse(**CampaignService(db).clear_marks(current_user.id))


# ---------------------------------------------------------------------------
# History + logs
# ---------------------------------------------------------------------------


@router.get("/history", response_model=CampaignHistoryResponse)
def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EmailLoggingService(db).list_history(current_user.id, page, page_size)


@router.get("/logs", response_model=EmailLogsResponse)
def get_logs(
    status: Optional[str] = Query(None, description="sent | failed"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return EmailLoggingService(db).list_logs(current_user.id, status, page, page_size)
