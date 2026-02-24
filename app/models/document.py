from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DocumentCategory(str, enum.Enum):
    LP_DECK = "lp_deck"
    FOUNDER_PACK = "founder_pack"
    DEAL_MEMO = "deal_memo"
    DATA_ROOM = "data_room"
    PITCH_DECK = "pitch_deck"
    REPORT = "report"
    LEGAL = "legal"
    OTHER = "other"


class DocumentAccess(str, enum.Enum):
    PUBLIC = "public"
    LP_ONLY = "lp_only"
    SYNDICATE_ONLY = "syndicate_only"
    ADMIN_ONLY = "admin_only"
    AUTHENTICATED = "authenticated"


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category: Mapped[DocumentCategory] = mapped_column(Enum(DocumentCategory), nullable=False)
    access_level: Mapped[DocumentAccess] = mapped_column(
        Enum(DocumentAccess), default=DocumentAccess.AUTHENTICATED, nullable=False
    )

    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_name: Mapped[str | None] = mapped_column(String(300), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    external_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    deal_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("deals.id"), nullable=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
