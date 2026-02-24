from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: str | None = None
    category: str = "other"
    access_level: str = "authenticated"
    external_url: str | None = None
    deal_id: int | None = None


class DocumentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    category: str | None = None
    access_level: str | None = None
    is_active: bool | None = None
    external_url: str | None = None


class DocumentResponse(BaseModel):
    id: int
    title: str
    description: str | None = None
    category: str
    access_level: str
    file_name: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
    external_url: str | None = None
    deal_id: int | None = None
    is_active: bool
    download_count: int
    created_at: datetime

    model_config = {"from_attributes": True}
