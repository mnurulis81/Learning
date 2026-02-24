from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DealStage(str, enum.Enum):
    SOURCING = "sourcing"
    SCREENING = "screening"
    DILIGENCE = "diligence"
    MEMO = "memo"
    DECISION = "decision"
    INVESTED = "invested"
    PASSED = "passed"


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    sector: Mapped[str] = mapped_column(String(100), nullable=False)
    stage: Mapped[DealStage] = mapped_column(Enum(DealStage), default=DealStage.SOURCING, nullable=False)
    investment_stage: Mapped[str] = mapped_column(String(50), nullable=False, default="Seed")

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    memo: Mapped[str | None] = mapped_column(Text, nullable=True)
    risks: Mapped[str | None] = mapped_column(Text, nullable=True)
    highlights: Mapped[str | None] = mapped_column(Text, nullable=True)

    target_raise: Mapped[str | None] = mapped_column(String(50), nullable=True)
    valuation: Mapped[str | None] = mapped_column(String(50), nullable=True)
    allocation_available: Mapped[str | None] = mapped_column(String(50), nullable=True)

    founder_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    founder_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)

    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_syndicate_deal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_fund_deal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

    optins: Mapped[list["DealOptIn"]] = relationship(back_populates="deal", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Deal {self.title} stage={self.stage.value}>"


class OptInStatus(str, enum.Enum):
    INTERESTED = "interested"
    COMMITTED = "committed"
    PASSED = "passed"


class DealOptIn(Base):
    __tablename__ = "deal_optins"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    deal_id: Mapped[int] = mapped_column(Integer, ForeignKey("deals.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    status: Mapped[OptInStatus] = mapped_column(Enum(OptInStatus), default=OptInStatus.INTERESTED, nullable=False)
    amount: Mapped[str | None] = mapped_column(String(50), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    deal: Mapped["Deal"] = relationship(back_populates="optins")
    user: Mapped["User"] = relationship(back_populates="deal_optins")  # type: ignore[name-defined] # noqa: F821
