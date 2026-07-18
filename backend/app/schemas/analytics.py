"""Pydantic schemas for Analytics (Stage 14).

These mirror the aggregated payloads produced by :class:`AnalyticsService`. Like
the dashboard schemas they are intentionally permissive (``extra: ignore``) so the
aggregation layer can add fields without breaking the API contract; the section
blocks stay as ``dict`` for the same reason.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

_CFG = {"extra": "ignore"}


class AnalyticsResponse(BaseModel):
    """Full analytics payload — one call powers the whole page."""

    user: dict = {}
    filters: dict = {}
    ats: dict = {}
    jobs: dict = {}
    applications: dict = {}
    emails: dict = {}
    performance: dict = {}
    trends: dict = {}
    insights: list[dict] = []
    recommendations: list[dict] = []
    comparison: dict = {}
    generated_at: Optional[str] = None
    model_config = _CFG


class SectionResponse(BaseModel):
    """Envelope for a single section endpoint (ats/jobs/applications/emails)."""

    section: dict = {}
    filters: dict = {}
    model_config = _CFG


class TrendsResponse(BaseModel):
    trends: dict = {}
    filters: dict = {}
    model_config = _CFG


class InsightsResponse(BaseModel):
    insights: list[dict] = []
    recommendations: list[dict] = []
    model_config = _CFG
