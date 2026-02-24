from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.error_handler import AuthorizationError, NotFoundError, ValidationError
from app.models.deal import Deal, DealOptIn, DealStage, OptInStatus
from app.models.user import User, UserRole
from app.schemas.deal import DealCreate, DealOptInCreate, DealOptInResponse, DealResponse, DealUpdate
from app.services.auth import get_current_user, require_admin

router = APIRouter(prefix="/deals", tags=["deals"])


@router.get("", response_model=list[DealResponse])
async def list_deals(
    stage: str | None = None,
    syndicate_only: bool = False,
    fund_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Deal)

    if user.role == UserRole.SYNDICATE:
        query = query.where(Deal.is_published == True, Deal.is_syndicate_deal == True)  # noqa: E712
    elif user.role == UserRole.LP:
        query = query.where(Deal.is_published == True)  # noqa: E712
    elif user.role != UserRole.ADMIN:
        raise AuthorizationError("You do not have access to deals")

    if stage:
        try:
            query = query.where(Deal.stage == DealStage(stage))
        except ValueError:
            raise ValidationError(f"Invalid stage: {stage}")
    if syndicate_only:
        query = query.where(Deal.is_syndicate_deal == True)  # noqa: E712
    if fund_only:
        query = query.where(Deal.is_fund_deal == True)  # noqa: E712

    query = query.order_by(Deal.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    deals = result.scalars().all()

    responses = []
    for deal in deals:
        r = DealResponse.model_validate(deal)
        r.optin_count = len(deal.optins)
        responses.append(r)
    return responses


@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(
    deal_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deal).where(Deal.id == deal_id))
    deal = result.scalar_one_or_none()
    if not deal:
        raise NotFoundError("Deal", deal_id)

    if user.role != UserRole.ADMIN and not deal.is_published:
        raise NotFoundError("Deal", deal_id)

    response = DealResponse.model_validate(deal)
    response.optin_count = len(deal.optins)
    return response


@router.post("", response_model=DealResponse, status_code=201)
async def create_deal(
    data: DealCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    deal = Deal(
        **data.model_dump(exclude_unset=True),
        created_by_id=user.id,
    )
    db.add(deal)
    await db.flush()
    await db.refresh(deal)
    response = DealResponse.model_validate(deal)
    response.optin_count = 0
    return response


@router.patch("/{deal_id}", response_model=DealResponse)
async def update_deal(
    deal_id: int,
    data: DealUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deal).where(Deal.id == deal_id))
    deal = result.scalar_one_or_none()
    if not deal:
        raise NotFoundError("Deal", deal_id)

    update_data = data.model_dump(exclude_unset=True)
    if "stage" in update_data:
        try:
            update_data["stage"] = DealStage(update_data["stage"])
        except ValueError:
            raise ValidationError(f"Invalid stage: {update_data['stage']}")

    for field, value in update_data.items():
        setattr(deal, field, value)
    await db.flush()
    await db.refresh(deal)
    response = DealResponse.model_validate(deal)
    response.optin_count = len(deal.optins)
    return response


@router.delete("/{deal_id}", status_code=204)
async def delete_deal(
    deal_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Deal).where(Deal.id == deal_id))
    deal = result.scalar_one_or_none()
    if not deal:
        raise NotFoundError("Deal", deal_id)
    await db.delete(deal)


@router.post("/{deal_id}/optin", response_model=DealOptInResponse, status_code=201)
async def opt_in(
    deal_id: int,
    data: DealOptInCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role not in (UserRole.SYNDICATE, UserRole.LP, UserRole.ADMIN):
        raise AuthorizationError("Only syndicate members and LPs can opt in")

    result = await db.execute(select(Deal).where(Deal.id == deal_id))
    deal = result.scalar_one_or_none()
    if not deal:
        raise NotFoundError("Deal", deal_id)
    if not deal.is_published:
        raise ValidationError("This deal is not currently open")
    if not deal.is_syndicate_deal and user.role == UserRole.SYNDICATE:
        raise ValidationError("This is not a syndicate deal")

    existing = await db.execute(
        select(DealOptIn).where(DealOptIn.deal_id == deal_id, DealOptIn.user_id == user.id)
    )
    if existing.scalar_one_or_none():
        raise ValidationError("You have already opted in for this deal")

    try:
        status = OptInStatus(data.status)
    except ValueError:
        raise ValidationError(f"Invalid status: {data.status}")

    optin = DealOptIn(
        deal_id=deal_id,
        user_id=user.id,
        status=status,
        amount=data.amount,
        notes=data.notes,
    )
    db.add(optin)
    await db.flush()
    await db.refresh(optin)
    return optin


@router.get("/{deal_id}/optins", response_model=list[DealOptInResponse])
async def list_optins(
    deal_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(DealOptIn).where(DealOptIn.deal_id == deal_id))
    return result.scalars().all()
