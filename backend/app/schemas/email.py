"""Pydantic schemas for the Cold Email Campaign module (Stage 12)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.services.email_template_service import SUPPORTED_VARIABLES


class TemplateUpdate(BaseModel):
    subject: str = Field(..., max_length=255)
    body: str
    signature: Optional[str] = None


class TemplateResponse(BaseModel):
    subject: str
    body: str
    signature: str = ""
    exists: bool = False
    updated_at: Optional[str] = None
    variables: list[str] = SUPPORTED_VARIABLES


class TemplatePreview(BaseModel):
    subject: str
    body: str


class SchedulerConfig(BaseModel):
    scheduler_enabled: bool = False
    send_time: str = "09:00"
    timezone: str = "UTC"
    daily_limit: int = 30
    last_run_date: Optional[str] = None
    paused: bool = False


class SchedulerUpdate(BaseModel):
    scheduler_enabled: Optional[bool] = None
    send_time: Optional[str] = None
    timezone: Optional[str] = None
    daily_limit: Optional[int] = None


class SendRequest(BaseModel):
    # "Number of emails to send" from the bulk-send screen. None / omitted means
    # send up to the remaining daily limit; a value caps this run below that.
    limit: Optional[int] = Field(None, ge=1, description="Max emails to send this run.")


class SendResponse(BaseModel):
    campaign_id: Optional[int] = None
    queued: int = 0
    sent: int = 0
    failed: int = 0
    attempted: int = 0
    message: str = ""


class RetryRequest(BaseModel):
    mode: str = Field("all", description="all | selected")
    ids: Optional[list[int]] = None


class ControlResponse(BaseModel):
    message: str
    paused: Optional[bool] = None
    stopped: Optional[bool] = None
    reset: Optional[int] = None


class CampaignProgress(BaseModel):
    total_contacts: int = 0
    pending: int = 0
    sent: int = 0
    failed: int = 0
    remaining_today: int = 0
    daily_limit: int = 30
    percentage: int = 0
    estimated_days_to_complete: int = 0
    paused: bool = False
    active_campaign: Optional[dict] = None


class GmailStatus(BaseModel):
    connected: bool = False
    email: Optional[str] = None
    connected_at: Optional[str] = None
    configured: bool = False


class StatusResponse(BaseModel):
    template_exists: bool
    progress: CampaignProgress
    scheduler: SchedulerConfig
    provider: str
    gmail: GmailStatus = GmailStatus()


class CampaignHistoryItem(BaseModel):
    id: int
    trigger: str
    status: str
    attempted: int
    sent: int
    failed: int
    duration_seconds: Optional[float] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class CampaignHistoryResponse(BaseModel):
    total: int
    page: int
    page_size: int
    campaigns: list[CampaignHistoryItem]


class EmailLogItem(BaseModel):
    id: int
    campaign_id: Optional[int] = None
    recipient: str
    status: str
    failure_reason: Optional[str] = None
    provider_response: Optional[str] = None
    sent_at: Optional[str] = None


class EmailLogsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    logs: list[EmailLogItem]
