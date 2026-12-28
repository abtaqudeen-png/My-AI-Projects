
import enum

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class TicketStatus(str, enum.Enum):
    NEW = "new"
    ASSIGNED = "assigned"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TicketSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketPriority(str, enum.Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)

    title = Column(String(150), nullable=False)

    description = Column(Text, nullable=False)

    maintenance_type = Column(String(50), nullable=False)

    building_number = Column(String(50), nullable=False)

    apartment_number = Column(String(50), nullable=False)

    severity = Column(
        Enum(TicketSeverity, native_enum=False),
        nullable=False,
        default=TicketSeverity.MEDIUM,
    )

    priority = Column(
        Enum(TicketPriority, native_enum=False),
        nullable=False,
        default=TicketPriority.NORMAL,
    )

    status = Column(
        Enum(TicketStatus, native_enum=False),
        nullable=False,
        default=TicketStatus.NEW,
    )

    # Safety floor: the lowest severity an admin edit may set. Set by
    # the system safety rules at creation (never lowered automatically
    # or by ML/LLM); admin edits may raise severity freely and lower
    # it only down to this floor, with a recorded reason.
    severity_floor = Column(
        Enum(TicketSeverity, native_enum=False),
        nullable=False,
        default=TicketSeverity.LOW,
    )

    # Who set the current classification: "system_rules" at creation,
    # "admin" after an admin classification edit.
    classification_source = Column(
        String(30), nullable=False, default="system_rules"
    )

    # SLA deadlines (derived from priority at creation and recomputed
    # from created_at when an admin changes priority/severity).
    response_due_at = Column(DateTime(timezone=True), nullable=True)
    resolution_due_at = Column(DateTime(timezone=True), nullable=True)
    # First response moment: technician acceptance, or an admin
    # assigning a waiting/critical ticket.
    responded_at = Column(DateTime(timezone=True), nullable=True)
    # Highest SLA escalation level already notified to admins
    # (0 none, 1 response overdue, 2 resolution overdue,
    # 3 resolution overdue by a full extra window). Persisted so
    # repeated checks never re-notify the same level.
    sla_escalation_level = Column(Integer, nullable=False, default=0)
    sla_escalated_at = Column(DateTime(timezone=True), nullable=True)

    # Extracted explicitly from the customer's description by the
    # analysis engine (system rules today); null when not mentioned.
    fault_location = Column(String(100), nullable=True)
    started_since = Column(String(100), nullable=True)

    cancellation_reason = Column(Text, nullable=True)

    # Customer's preferred visit time/note (optional, informational
    # only: never affects SLA, matching, severity or safety).
    preferred_visit_at = Column(DateTime(timezone=True), nullable=True)
    preferred_visit_note = Column(String(500), nullable=True)

    # Phase 4: origin of the ticket ("customer" | "preventive") and
    # the preventive plan/occurrence that generated it, if any.
    source = Column(String(20), nullable=False, default="customer")
    preventive_plan_id = Column(
        Integer, ForeignKey("preventive_plans.id", use_alter=True), nullable=True, index=True
    )
    preventive_occurrence_id = Column(
        Integer,
        ForeignKey("preventive_occurrences.id", use_alter=True),
        nullable=True,
        index=True,
    )

    # Phase 4: approved-cost total is hidden from the customer unless
    # an admin explicitly marks it visible.
    cost_visible_to_customer = Column(
        Boolean, nullable=False, default=False
    )

    # Phase 4: persisted experimental ML suggestion at creation
    # (suggestion only; rules decided type/severity/priority/safety)
    # plus the admin-reviewed ground-truth label for real training
    # data. Review never retroactively changes severity/priority.
    rules_category = Column(String(50), nullable=True)
    ml_category = Column(String(50), nullable=True)
    ml_category_ar = Column(String(50), nullable=True)
    ml_confidence = Column(Float, nullable=True)
    ml_low_confidence = Column(Boolean, nullable=True)
    ml_model_version = Column(String(80), nullable=True)
    ml_final_label = Column(String(50), nullable=True)
    ml_reviewed_by = Column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    ml_reviewed_at = Column(DateTime(timezone=True), nullable=True)
    ml_review_note = Column(Text, nullable=True)

    # Why a NEW ticket is still waiting for assignment (Phase 3
    # matching): Arabic, admin-facing; cleared once assigned.
    waiting_reason = Column(Text, nullable=True)

    # Reopen bookkeeping: how many times the ticket was reopened after
    # completion, when/why last time, and how many completions it has
    # had (ratings attach to a completion number).
    reopen_count = Column(Integer, nullable=False, default=0)
    reopened_at = Column(DateTime(timezone=True), nullable=True)
    last_reopen_reason = Column(Text, nullable=True)
    completion_count = Column(Integer, nullable=False, default=0)

    cancelled_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    customer_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    technician_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    assignments = relationship(
        "TicketAssignment",
        back_populates="ticket",
        cascade="all, delete-orphan",
    )

    history = relationship(
        "TicketHistory",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketHistory.id",
    )

    notifications = relationship(
        "Notification",
        back_populates="ticket",
    )

    comments = relationship(
        "TicketComment",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketComment.id",
    )

    attachments = relationship(
        "TicketAttachment",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketAttachment.id",
    )

    cost_entries = relationship(
        "TicketCostEntry",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketCostEntry.id",
    )

    ratings = relationship(
        "TicketRating",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="TicketRating.completion_number",
    )

    arrival_at = Column(DateTime(timezone=True), nullable=True)

    started_at = Column(DateTime(timezone=True), nullable=True)

    completed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    customer = relationship(
        "User",
        foreign_keys="Ticket.customer_id",
        back_populates="created_tickets",
    )

    technician = relationship(
        "User",
        foreign_keys="Ticket.technician_id",
        back_populates="assigned_tickets",
    )
