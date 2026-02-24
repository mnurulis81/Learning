from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Query, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.middleware.error_handler import (
    AuthorizationError,
    FileUploadError,
    NotFoundError,
    ValidationError,
)
from app.models.document import Document, DocumentAccess, DocumentCategory
from app.models.user import User, UserRole
from app.schemas.document import DocumentCreate, DocumentResponse, DocumentUpdate
from app.services.auth import get_current_user, require_admin

router = APIRouter(prefix="/documents", tags=["documents"])


def _check_access(doc: Document, user: User) -> None:
    if user.role == UserRole.ADMIN:
        return
    if doc.access_level == DocumentAccess.ADMIN_ONLY:
        raise AuthorizationError("Admin-only document")
    if doc.access_level == DocumentAccess.LP_ONLY and user.role != UserRole.LP:
        raise AuthorizationError("LP-only document")
    if doc.access_level == DocumentAccess.SYNDICATE_ONLY and user.role != UserRole.SYNDICATE:
        raise AuthorizationError("Syndicate-only document")


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    category: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Document).where(Document.is_active == True)  # noqa: E712

    if user.role != UserRole.ADMIN:
        allowed = [DocumentAccess.PUBLIC, DocumentAccess.AUTHENTICATED]
        if user.role == UserRole.LP:
            allowed.append(DocumentAccess.LP_ONLY)
        elif user.role == UserRole.SYNDICATE:
            allowed.append(DocumentAccess.SYNDICATE_ONLY)
        query = query.where(Document.access_level.in_(allowed))

    if category:
        try:
            query = query.where(Document.category == DocumentCategory(category))
        except ValueError:
            raise ValidationError(f"Invalid category: {category}")

    query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", doc_id)
    _check_access(doc, user)
    return doc


@router.post("", response_model=DocumentResponse, status_code=201)
async def create_document(
    data: DocumentCreate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        cat = DocumentCategory(data.category)
    except ValueError:
        raise ValidationError(f"Invalid category: {data.category}")
    try:
        access = DocumentAccess(data.access_level)
    except ValueError:
        raise ValidationError(f"Invalid access level: {data.access_level}")

    doc = Document(
        title=data.title,
        description=data.description,
        category=cat,
        access_level=access,
        external_url=data.external_url,
        deal_id=data.deal_id,
        uploaded_by_id=user.id,
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)
    return doc


@router.post("/{doc_id}/upload", response_model=DocumentResponse)
async def upload_file(
    doc_id: int,
    file: UploadFile = File(...),
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()

    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", doc_id)

    if not file.filename:
        raise FileUploadError("No filename provided")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in settings.allowed_extensions_list:
        raise FileUploadError(f"File type '.{ext}' not allowed. Allowed: {settings.allowed_extensions}")

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise FileUploadError(f"File exceeds {settings.max_upload_size_mb}MB limit")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"{uuid.uuid4().hex}.{ext}"
    file_path = upload_dir / safe_name

    with open(file_path, "wb") as f:
        f.write(content)

    doc.file_path = str(file_path)
    doc.file_name = file.filename
    doc.file_size = len(content)
    doc.mime_type = file.content_type
    await db.flush()
    await db.refresh(doc)
    return doc


@router.patch("/{doc_id}", response_model=DocumentResponse)
async def update_document(
    doc_id: int,
    data: DocumentUpdate,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", doc_id)

    update_data = data.model_dump(exclude_unset=True)
    if "category" in update_data:
        try:
            update_data["category"] = DocumentCategory(update_data["category"])
        except ValueError:
            raise ValidationError(f"Invalid category: {update_data['category']}")
    if "access_level" in update_data:
        try:
            update_data["access_level"] = DocumentAccess(update_data["access_level"])
        except ValueError:
            raise ValidationError(f"Invalid access level: {update_data['access_level']}")

    for field, value in update_data.items():
        setattr(doc, field, value)
    await db.flush()
    await db.refresh(doc)
    return doc


@router.delete("/{doc_id}", status_code=204)
async def delete_document(
    doc_id: int,
    user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Document", doc_id)

    if doc.file_path and os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    await db.delete(doc)
