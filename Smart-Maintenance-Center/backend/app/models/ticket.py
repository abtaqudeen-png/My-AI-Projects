
import enum

from sqlalchemy import (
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

    # Extracted explicitly from the customer's description by the
    # analysis engine (system rules today); null when not mentioned.
    fault_location = Column(String(100), nullable=True)
    started_since = Column(String(100), nullable=True)

    cancellation_reason = Column(Text, nullable=True)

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
