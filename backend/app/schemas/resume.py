from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ResumeUpdate(BaseModel):
    """Payload for renaming a resume (PUT /resume/{id})."""
    resume_name: str = Field(..., min_length=1, max_length=150)


class ResumeResponse(BaseModel):
    """Public representation of a resume row.

    `created_at` is surfaced to clients as `uploaded_at` to match the product spec
    while keeping the underlying column name consistent with the rest of the schema.
    """
    id: int
    user_id: int
    resume_name: str
    file_name: str
    file_size: int
    file_type: str
    is_active: bool
    uploaded_at: datetime = Field(..., validation_alias="created_at")
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }


class ResumeListResponse(BaseModel):
    """Envelope returned by GET /resume."""
    total: int
    active_resume_id: Optional[int] = None
    resumes: list[ResumeResponse]


class MessageResponse(BaseModel):
    """Simple message envelope for delete/action confirmations."""
    message: str
