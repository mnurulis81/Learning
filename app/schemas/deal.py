from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DealCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    company_name: str = Field(..., min_length=1, max_length=200)
    sector: str = Field(..., min_length=1, max_length=100)
    investment_stage: str = "Seed"
    summary: str | None = None
    memo: str | None = None
    risks: str | None = None
    highlights: str | None = None
    target_raise: str | None = None
    valuation: str | None = None
    allocation_available: str | None = None
    founder_name: str | None = None
    founder_email: str | None = None
    website: str | None = None
    is_syndicate_deal: bool = False
    is_fund_deal: bool = False
    deadline: datetime | None = None


class DealUpdate(BaseModel):
    title: str | None = None
    company_name: str | None = None
    sector: str | None = None
    stage: str | None = None
    investment_stage: str | None = None
    summary: str | None = None
    memo: str | None = None
    risks: str | None = None
    highlights: str | None = None
    target_raise: str | None = None
    valuation: str | None = None
    allocation_available: str | None = None
    founder_name: str | None = None
    founder_email: str | None = None
    website: str | None = None
    is_published: bool | None = None
    is_syndicate_deal: bool | None = None
    is_fund_deal: bool | None = None
    deadline: datetime | None = None


class DealResponse(BaseModel):
    id: int
    title: str
    company_name: str
    sector: str
    stage: str
    investment_stage: str
    summary: str | None = None
    memo: str | None = None
    risks: str | None = None
    highlights: str | None = None
    target_raise: str | None = None
    valuation: str | None = None
    allocation_available: str | None = None
    founder_name: str | None = None
    website: str | None = None
    is_published: bool
    is_syndicate_deal: bool
    is_fund_deal: bool
    deadline: datetime | None = None
    created_at: datetime
    optin_count: int = 0

    model_config = {"from_attributes": True}


class DealOptInCreate(BaseModel):
    deal_id: int
    status: str = "interested"
    amount: str | None = None
    notes: str | None = None


class DealOptInResponse(BaseModel):
    id: int
    deal_id: int
    user_id: int
    status: str
    amount: str | None = None
    notes: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
