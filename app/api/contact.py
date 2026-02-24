from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.middleware.error_handler import NotFoundError, ValidationError
from app.models.contact import ContactSubmission
from app.models.user import User
from app.schemas.contact import ContactSubmissionCreate, ContactSubmissionResponse
from app.services.auth import require_admin

router = APIRouter(prefix="/contact", tags=["contact"])


@router.post("", response_model=ContactSubmissionResponse, status_code=201)
async def submit_contact(
    data: ContactSubmissionCreate,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    if not settings.feature_contact_form_enabled:
        raise ValidationError("Contact form is currently disabled")

    submission = ContactSubmission(**data.model_dump())
    db.add(submission)
    await db.flush()
    await db.refresh(submission)
    return submission


@router.get("", response_model=list[ContactSubmissionResponse])
async def list_submissions(
    is_read: bool | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(ContactSubmission).where(ContactSubmission.is_archived == False)  # noqa: E712
    if is_read is not None:
        query = query.where(ContactSubmission.is_read == is_read)
    query = query.order_by(ContactSubmission.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/{sub_id}/read", response_model=ContactSubmissionResponse)
async def mark_read(
    sub_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(ContactSubmission).where(ContactSubmission.id == sub_id))
    sub = result.scalar_one_or_none()
    if not sub:
        raise NotFoundError("Submission", sub_id)
    sub.is_read = True
    await db.flush()
    await db.refresh(sub)
    return sub


@router.patch("/{sub_id}/archive", response_model=ContactSubmissionResponse)
async def archive_submission(
    sub_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(ContactSubmission).where(ContactSubmission.id == sub_id))
    sub = result.scalar_one_or_none()
    if not sub:
        raise NotFoundError("Submission", sub_id)
    sub.is_archived = True
    await db.flush()
    await db.refresh(sub)
    return sub
