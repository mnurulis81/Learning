from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.error_handler import NotFoundError, ValidationError
from app.models.portfolio import InvestmentVehicle, PortfolioCompany
from app.models.user import User
from app.schemas.portfolio import PortfolioCompanyCreate, PortfolioCompanyResponse, PortfolioCompanyUpdate
from app.services.auth import get_current_user, require_admin

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("", response_model=list[PortfolioCompanyResponse])
async def list_portfolio(
    vehicle: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(PortfolioCompany).where(PortfolioCompany.is_active == True)  # noqa: E712

    from app.models.user import UserRole
    if user.role != UserRole.ADMIN:
        query = query.where(PortfolioCompany.is_public == True)  # noqa: E712

    if vehicle:
        try:
            query = query.where(PortfolioCompany.vehicle == InvestmentVehicle(vehicle))
        except ValueError:
            raise ValidationError(f"Invalid vehicle: {vehicle}")

    query = query.order_by(PortfolioCompany.display_order, PortfolioCompany.created_at.desc())
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{company_id}", response_model=PortfolioCompanyResponse)
async def get_company(
    company_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PortfolioCompany).where(PortfolioCompany.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise NotFoundError("Company", company_id)
    return company


@router.post("", response_model=PortfolioCompanyResponse, status_code=201)
async def create_company(
    data: PortfolioCompanyCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        vehicle = InvestmentVehicle(data.vehicle)
    except ValueError:
        raise ValidationError(f"Invalid vehicle: {data.vehicle}")

    company = PortfolioCompany(
        **{**data.model_dump(exclude_unset=True), "vehicle": vehicle},
    )
    db.add(company)
    await db.flush()
    await db.refresh(company)
    return company


@router.patch("/{company_id}", response_model=PortfolioCompanyResponse)
async def update_company(
    company_id: int,
    data: PortfolioCompanyUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PortfolioCompany).where(PortfolioCompany.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise NotFoundError("Company", company_id)

    update_data = data.model_dump(exclude_unset=True)
    if "vehicle" in update_data:
        try:
            update_data["vehicle"] = InvestmentVehicle(update_data["vehicle"])
        except ValueError:
            raise ValidationError(f"Invalid vehicle: {update_data['vehicle']}")

    for field, value in update_data.items():
        setattr(company, field, value)
    await db.flush()
    await db.refresh(company)
    return company


@router.delete("/{company_id}", status_code=204)
async def delete_company(
    company_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(PortfolioCompany).where(PortfolioCompany.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise NotFoundError("Company", company_id)
    await db.delete(company)
