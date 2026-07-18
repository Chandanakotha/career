"""Pydantic schemas for the Dashboard (Stage 13).

These mirror the aggregated payloads produced by :class:`DashboardService`. They
are intentionally permissive (``extra: ignore``) so the aggregation layer can add
fields without breaking the API contract.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

_CFG = {"extra": "ignore"}


class UserBlock(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    member_since: Optional[str] = None
    model_config = _CFG


class StatsBlock(BaseModel):
    total_resumes: int = 0
    active_resume: Optional[str] = None
    active_resume_id: Optional[int] = None
    total_ats_reports: int = 0
    average_ats_score: int = 0
    total_job_descriptions: int = 0
    average_jd_match_score: int = 0
    applications: int = 0
    interviews: int = 0
    offers: int = 0
    contacts: int = 0
    emails_sent: int = 0
    emails_failed: int = 0
    pending_emails: int = 0
    model_config = _CFG


class ActivityItem(BaseModel):
    type: str
    title: str
    description: Optional[str] = None
    timestamp: Optional[str] = None
    entity_id: Optional[int] = None
    model_config = _CFG


class NotificationItem(BaseModel):
    id: str
    type: str
    title: str
    message: str
    action_label: Optional[str] = None
    action_path: Optional[str] = None
    model_config = _CFG


class TipItem(BaseModel):
    id: str
    title: str
    message: str
    action_label: Optional[str] = None
    action_path: Optional[str] = None
    model_config = _CFG


class SearchResult(BaseModel):
    type: str
    label: str
    sublabel: Optional[str] = None
    path: str
    model_config = _CFG


# ---- Response envelopes -------------------------------------------------

class DashboardResponse(BaseModel):
    """Full dashboard payload — permissive so nested blocks stay flexible."""

    user: dict = {}
    stats: dict = {}
    ats: dict = {}
    jobs: dict = {}
    applications: dict = {}
    email: dict = {}
    recent_items: dict = {}
    charts: dict = {}
    activity: list[dict] = []
    notifications: list[dict] = []
    tips: list[dict] = []
    model_config = _CFG


class StatsResponse(BaseModel):
    stats: StatsBlock


class ActivityResponse(BaseModel):
    activity: list[ActivityItem] = []


class NotificationsResponse(BaseModel):
    notifications: list[NotificationItem] = []
    tips: list[TipItem] = []


class SearchResponse(BaseModel):
    query: str
    total: int
    results: list[SearchResult] = []
