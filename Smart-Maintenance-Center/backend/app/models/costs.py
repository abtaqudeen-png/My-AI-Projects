"""Ticket costs and a simple spare-parts catalog (Phase 4).

Money is stored as integer halalas (1 SAR = 100 halalas) — never
floats. Cost entries start as drafts; an admin approves them. The
customer sees only the approved total, and only when an admin marks
the ticket's costs visible (default hidden).
"""

import enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class CostKind(str, enum.Enum):
    PART = "part"
    LABOR = "labor"
    OTHER = "other"


class CostStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"


class Part(Base):
    """Simple admin-managed parts catalog (not full inventory)."""

    __tablename__ = "parts"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False, index=True)
    default_price_halalas = Column(Integer, nullable=False, default=0)
    # Null stock = not tracked.
    stock_qty = Column(Integer, nullable=True)
    low_stock_threshold = Column(Integer, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class TicketCostEntry(Base):
    __tablename__ = "ticket_cost_entries"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=False, index=True
    )
    kind = Column(
        Enum(CostKind, native_enum=False),
        nullable=False,
        default=CostKind.PART,
    )
    part_id = Column(
        Integer, ForeignKey("parts.id"), nullable=True, index=True
    )
    description = Column(String(200), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    unit_price_halalas = Column(Integer, nullable=False, default=0)
    total_halalas = Column(Integer, nullable=False, default=0)
    status = Column(
        Enum(CostStatus, native_enum=False),
        nullable=False,
        default=CostStatus.DRAFT,
    )
    # True while this entry's quantity is deducted from tracked stock,
    # so edit/delete restores exactly once.
    stock_decremented = Column(Boolean, nullable=False, default=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    ticket = relationship("Ticket", back_populates="cost_entries")
    part = relationship("Part", foreign_keys="TicketCostEntry.part_id")
    creator = relationship("User", foreign_keys="TicketCostEntry.created_by")
    approver = relationship("User", foreign_keys="TicketCostEntry.approved_by")
