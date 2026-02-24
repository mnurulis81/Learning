from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class ContactSubmissionCreate(BaseModel):
    path: str = Field(..., min_length=1, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    city: str | None = None
    linkedin_url: str | None = None
    message: str | None = None


class ContactSubmissionResponse(BaseModel):
    id: int
    path: str
    full_name: str
    email: str
    city: str | None = None
    linkedin_url: str | None = None
    message: str | None = None
    is_read: bool
    is_archived: bool
    created_at: datetime

    model_config = {"from_attributes": True}
