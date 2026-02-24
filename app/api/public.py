from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.portfolio import PortfolioCompany
from app.schemas.portfolio import PortfolioCompanyResponse

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/config")
async def public_config():
    """Exposes non-sensitive configuration for the landing page."""
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "app_tagline": settings.app_tagline,
        "app_description": settings.app_description,
        "brand_primary_color": settings.brand_primary_color,
        "brand_secondary_color": settings.brand_secondary_color,
        "brand_logo_url": settings.brand_logo_url,
        "brand_contact_email": settings.brand_contact_email,
        "brand_locations": settings.brand_locations,
        "fund": {
            "target_size": settings.fund_target_size,
            "min_commitment": settings.fund_min_commitment,
            "mgmt_fee": settings.fund_mgmt_fee,
            "carry": settings.fund_carry,
            "vehicle": settings.fund_vehicle,
        },
        "syndicate": {
            "annual_fee": settings.syndicate_annual_fee,
            "carry": settings.syndicate_carry,
            "min_investment": settings.syndicate_min_investment,
        },
        "thesis": {
            "stages": settings.thesis_stages,
            "sectors": settings.thesis_sectors,
            "geography": settings.thesis_geography,
        },
        "features": {
            "syndicate_enabled": settings.feature_syndicate_enabled,
            "founder_portal_enabled": settings.feature_founder_portal_enabled,
            "document_downloads_enabled": settings.feature_document_downloads_enabled,
            "public_portfolio_enabled": settings.feature_public_portfolio_enabled,
            "contact_form_enabled": settings.feature_contact_form_enabled,
        },
        "compliance_disclaimer": settings.compliance_disclaimer,
    }


@router.get("/portfolio", response_model=list[PortfolioCompanyResponse])
async def public_portfolio(db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    if not settings.feature_public_portfolio_enabled:
        return []

    query = (
        select(PortfolioCompany)
        .where(PortfolioCompany.is_active == True, PortfolioCompany.is_public == True)  # noqa: E712
        .order_by(PortfolioCompany.display_order, PortfolioCompany.created_at.desc())
    )
    result = await db.execute(query)
    return result.scalars().all()
