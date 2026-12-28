"""Scheduled preventive-maintenance plans and their occurrences (Phase 4).

A plan recurs (weekly/monthly/quarterly/custom days). Each due cycle
is one ``PreventiveOccurrence`` row, unique per (plan, due_at), so
opportunistic generation on admin reads can never create two tickets
for the same cycle. Completing the generated ticket (or skipping the
cycle with a reason) advances the plan's next due date.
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
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class FrequencyKind(str, enum.Enum):
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    CUSTOM = "custom"


class OccurrenceStatus(str, enum.Enum):
    GENERATED = "generated"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    POSTPONED = "postponed"


class PreventivePlan(Base):
    __tablename__ = "preventive_plans"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    maintenance_type = Column(String(50), nullable=False)
    building_number = Column(String(50), nullable=False)
    # Null apartment = building-wide plan.
    apartment_number = Column(String(50), nullable=True)
    # Linked customer for unit plans; null for building-wide plans
    # (generated tickets are then owned internally by the creating
    # admin account and never shown to a customer as their ticket).
    customer_id = Column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    frequency_kind = Column(
        Enum(FrequencyKind, native_enum=False),
        nullable=False,
        default=FrequencyKind.MONTHLY,
    )
    # Nominal cycle length; required for custom, derived otherwise.
    interval_days = Column(Integer, nullable=False, default=30)
    next_due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    preferred_technician_id = Column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    checklist = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    # Customer confirmation of the upcoming visit (current cycle only;
    # cleared when the cycle advances/postpones). A reschedule request
    # is stored for the admin to decide -- it never moves next_due_at
    # by itself.
    customer_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    customer_reschedule_at = Column(DateTime(timezone=True), nullable=True)
    customer_reschedule_note = Column(Text, nullable=True)
    customer_reschedule_requested_at = Column(
        DateTime(timezone=True), nullable=True
    )
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    last_generated_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    customer = relationship("User", foreign_keys="PreventivePlan.customer_id")
    preferred_technician = relationship(
        "User", foreign_keys="PreventivePlan.preferred_technician_id"
    )
    occurrences = relationship(
        "PreventiveOccurrence",
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="PreventiveOccurrence.id.desc()",
    )


class PreventiveOccurrence(Base):
    __tablename__ = "preventive_occurrences"
    __table_args__ = (
        UniqueConstraint(
            "plan_id", "due_at", name="uq_preventive_occurrence_plan_due"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(
        Integer,
        ForeignKey("preventive_plans.id"),
        nullable=False,
        index=True,
    )
    due_at = Column(DateTime(timezone=True), nullable=False)
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=True, index=True
    )
    status = Column(
        Enum(OccurrenceStatus, native_enum=False),
        nullable=False,
        default=OccurrenceStatus.GENERATED,
    )
    skip_reason = Column(Text, nullable=True)
    generated_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    plan = relationship("PreventivePlan", back_populates="occurrences")
    ticket = relationship("Ticket", foreign_keys="PreventiveOccurrence.ticket_id")
