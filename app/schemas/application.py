from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class ApplicationCreate(BaseModel):
    application_type: str = Field(..., pattern="^(founder|lp|syndicate|partner)$")
    full_name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    phone: str | None = None
    city: str | None = None
    linkedin_url: str | None = None
    company_name: str | None = None
    company_website: str | None = None
    sector: str | None = None
    stage: str | None = None
    pitch_summary: str | None = None
    deck_url: str | None = None
    raise_amount: str | None = None
    message: str | None = None


class ApplicationUpdate(BaseModel):
    status: str | None = None
    admin_notes: str | None = None


class ApplicationResponse(BaseModel):
    id: int
    application_type: str
    status: str
    full_name: str
    email: str
    phone: str | None = None
    city: str | None = None
    linkedin_url: str | None = None
    company_name: str | None = None
    company_website: str | None = None
    sector: str | None = None
    stage: str | None = None
    pitch_summary: str | None = None
    deck_url: str | None = None
    raise_amount: str | None = None
    message: str | None = None
    admin_notes: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None

    model_config = {"from_attributes": True}
