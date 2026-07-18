"""Pydantic schemas for Settings (Stage 15).

Every update schema has all-optional fields: the API only touches what is
actually sent, so a section can be saved without echoing back the settings it
doesn't own. Response blocks stay as ``dict`` (as in the dashboard and analytics
schemas) so the services can add fields without breaking the contract.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

_CFG = {"extra": "ignore"}


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------
class SettingsResponse(BaseModel):
    """Full settings payload — one call powers the whole page."""

    profile: dict = {}
    account: dict = {}
    security: dict = {}
    preferences: dict = {}
    notifications: dict = {}
    data: dict = {}
    about: dict = {}
    model_config = _CFG


class ProfileResponse(BaseModel):
    profile: dict = {}
    model_config = _CFG


class PreferencesResponse(BaseModel):
    preferences: dict = {}
    model_config = _CFG


class NotificationsResponse(BaseModel):
    notifications: dict = {}
    model_config = _CFG


class MessageResponse(BaseModel):
    message: str
    model_config = _CFG


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------
class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, max_length=100)
    job_title: Optional[str] = Field(None, max_length=120)
    linkedin_url: Optional[str] = Field(None, max_length=500)
    github_url: Optional[str] = Field(None, max_length=500)
    portfolio_url: Optional[str] = Field(None, max_length=500)


class EmailChangeRequest(BaseModel):
    """Step 1 of an email change: prove the password, name the new address."""

    new_email: str
    password: str


class EmailChangeVerify(BaseModel):
    """Step 2: the code sent to the new address."""

    code: str = Field(..., min_length=6, max_length=6)


class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6, max_length=100)


class PreferencesUpdate(BaseModel):
    # Resume
    active_resume_id: Optional[int] = None
    auto_run_ats: Optional[bool] = None
    resume_sort_order: Optional[str] = None
    # Application
    default_application_status: Optional[str] = None
    default_application_sort: Optional[str] = None
    default_application_filter: Optional[str] = None
    # Email campaign (delegated to the Stage 12 modules that own these)
    daily_limit: Optional[int] = None
    send_time: Optional[str] = None
    timezone: Optional[str] = None
    scheduler_enabled: Optional[bool] = None
    sender_name: Optional[str] = None
    signature: Optional[str] = None


class NotificationsUpdate(BaseModel):
    """Partial map of ``{key: enabled}``; unknown keys are ignored."""

    preferences: dict = {}


class AccountDeleteRequest(BaseModel):
    password: str
