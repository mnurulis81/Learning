from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.error_handler import AuthorizationError, NotFoundError, ValidationError
from app.models.application import Application, ApplicationStatus, ApplicationType
from app.models.user import User, UserRole
from app.schemas.application import ApplicationCreate, ApplicationResponse, ApplicationUpdate
from app.services.auth import get_current_user, get_optional_user, require_admin
from app.services.email import send_application_received_email, send_status_update_email

router = APIRouter(prefix="/applications", tags=["applications"])


@router.post("", response_model=ApplicationResponse, status_code=201)
async def create_application(
    data: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    try:
        app_type = ApplicationType(data.application_type)
    except ValueError:
        raise ValidationError(f"Invalid application type: {data.application_type}")

    application = Application(
        user_id=user.id if user else None,
        application_type=app_type,
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        city=data.city,
        linkedin_url=data.linkedin_url,
        company_name=data.company_name,
        company_website=data.company_website,
        sector=data.sector,
        stage=data.stage,
        pitch_summary=data.pitch_summary,
        deck_url=data.deck_url,
        raise_amount=data.raise_amount,
        message=data.message,
    )
    db.add(application)
    await db.flush()
    await db.refresh(application)

    await send_application_received_email(data.email, data.full_name, data.application_type)
    return application


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(
    status: str | None = None,
    application_type: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Application)

    if user.role != UserRole.ADMIN:
        query = query.where(Application.user_id == user.id)

    if status:
        try:
            query = query.where(Application.status == ApplicationStatus(status))
        except ValueError:
            raise ValidationError(f"Invalid status: {status}")
    if application_type:
        try:
            query = query.where(Application.application_type == ApplicationType(application_type))
        except ValueError:
            raise ValidationError(f"Invalid type: {application_type}")

    query = query.order_by(Application.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{app_id}", response_model=ApplicationResponse)
async def get_application(
    app_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Application).where(Application.id == app_id))
    application = result.scalar_one_or_none()
    if not application:
        raise NotFoundError("Application", app_id)
    if user.role != UserRole.ADMIN and application.user_id != user.id:
        raise AuthorizationError("You can only view your own applications")
    return application


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(
    app_id: int,
    data: ApplicationUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Application).where(Application.id == app_id))
    application = result.scalar_one_or_none()
    if not application:
        raise NotFoundError("Application", app_id)

    old_status = application.status

    if data.status:
        try:
            application.status = ApplicationStatus(data.status)
        except ValueError:
            raise ValidationError(f"Invalid status: {data.status}")
        application.reviewed_at = datetime.now(timezone.utc)
        application.reviewed_by_id = user.id

    if data.admin_notes is not None:
        application.admin_notes = data.admin_notes

    await db.flush()
    await db.refresh(application)

    if data.status and old_status != application.status:
        await send_status_update_email(application.email, application.full_name, application.status.value)

    return application
