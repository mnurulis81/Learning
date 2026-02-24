from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.error_handler import NotFoundError, ValidationError
from app.models.application import Application
from app.models.contact import ContactSubmission
from app.models.deal import Deal
from app.models.portfolio import PortfolioCompany
from app.models.user import User, UserRole
from app.schemas.user import UserAdminUpdate, UserResponse
from app.services.auth import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard")
async def admin_dashboard(
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    users_count = (await db.execute(select(func.count(User.id)))).scalar() or 0
    pending_users = (
        await db.execute(
            select(func.count(User.id)).where(User.is_approved == False, User.role != UserRole.ADMIN)  # noqa: E712
        )
    ).scalar() or 0
    deals_count = (await db.execute(select(func.count(Deal.id)))).scalar() or 0
    apps_count = (await db.execute(select(func.count(Application.id)))).scalar() or 0
    portfolio_count = (await db.execute(select(func.count(PortfolioCompany.id)))).scalar() or 0
    unread_contacts = (
        await db.execute(
            select(func.count(ContactSubmission.id)).where(ContactSubmission.is_read == False)  # noqa: E712
        )
    ).scalar() or 0

    return {
        "total_users": users_count,
        "pending_approvals": pending_users,
        "total_deals": deals_count,
        "total_applications": apps_count,
        "portfolio_companies": portfolio_count,
        "unread_contacts": unread_contacts,
    }


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    role: str | None = None,
    is_approved: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(User)

    if role:
        try:
            query = query.where(User.role == UserRole(role))
        except ValueError:
            raise ValidationError(f"Invalid role: {role}")
    if is_approved is not None:
        query = query.where(User.is_approved == is_approved)

    query = query.order_by(User.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if not target:
        raise NotFoundError("User", user_id)
    return target


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    data: UserAdminUpdate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if not target:
        raise NotFoundError("User", user_id)

    update_data = data.model_dump(exclude_unset=True)
    if "role" in update_data:
        try:
            update_data["role"] = UserRole(update_data["role"])
        except ValueError:
            raise ValidationError(f"Invalid role: {update_data['role']}")

    for field, value in update_data.items():
        setattr(target, field, value)

    await db.flush()
    await db.refresh(target)
    return target
