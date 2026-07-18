"""Pydantic schemas for the Contact Management module (Stage 11)."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from app.utils.contact_status import STATUSES


class ContactCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    email: str = Field(..., min_length=3, max_length=254)
    company: Optional[str] = Field(None, max_length=150)
    job_title: Optional[str] = Field(None, max_length=150)
    phone: Optional[str] = Field(None, max_length=50)
    linkedin: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = None
    status: Optional[str] = None


class ContactUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=150)
    email: Optional[str] = Field(None, max_length=254)
    company: Optional[str] = Field(None, max_length=150)
    job_title: Optional[str] = Field(None, max_length=150)
    phone: Optional[str] = Field(None, max_length=50)
    linkedin: Optional[str] = Field(None, max_length=500)
    notes: Optional[str] = None
    status: Optional[str] = None


class ContactOut(BaseModel):
    id: int
    name: str
    email: str
    company: Optional[str] = None
    job_title: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    notes: Optional[str] = None
    status: str
    imported_date: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = {"extra": "ignore"}


class ContactSummary(BaseModel):
    total: int = 0
    not_mailed: int = 0
    mailed: int = 0
    failed: int = 0
    invalid_email: int = 0


class ContactListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    statuses: list[str] = STATUSES
    summary: ContactSummary
    contacts: list[ContactOut]


class ImportSummary(BaseModel):
    total_records: int = 0
    imported: int = 0
    updated: int = 0
    replaced: int = 0
    duplicates_skipped: int = 0
    invalid_records: int = 0
    errors: list[str] = []


class ImportResponse(BaseModel):
    summary: ImportSummary
    message: str


class BulkActionRequest(BaseModel):
    action: str = Field(..., description="delete | status")
    ids: list[int] = Field(..., min_length=1)
    status: Optional[str] = None


class BulkActionResponse(BaseModel):
    affected: int
    message: str


class MessageResponse(BaseModel):
    message: str
