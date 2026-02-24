from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PortfolioCompanyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    sector: str = Field(..., min_length=1, max_length=100)
    stage: str = "Seed"
    vehicle: str = "fund"
    description: str | None = None
    website: str | None = None
    logo_url: str | None = None
    founder_name: str | None = None
    investment_date: str | None = None
    investment_amount: str | None = None
    is_public: bool = True
    display_order: int = 0


class PortfolioCompanyUpdate(BaseModel):
    name: str | None = None
    sector: str | None = None
    stage: str | None = None
    vehicle: str | None = None
    description: str | None = None
    website: str | None = None
    logo_url: str | None = None
    founder_name: str | None = None
    investment_date: str | None = None
    investment_amount: str | None = None
    is_public: bool | None = None
    is_active: bool | None = None
    display_order: int | None = None


class PortfolioCompanyResponse(BaseModel):
    id: int
    name: str
    sector: str
    stage: str
    vehicle: str
    description: str | None = None
    website: str | None = None
    logo_url: str | None = None
    founder_name: str | None = None
    investment_date: str | None = None
    investment_amount: str | None = None
    is_public: bool
    is_active: bool
    display_order: int
    created_at: datetime

    model_config = {"from_attributes": True}
