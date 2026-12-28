import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base
from app.models.ticket import TicketStatus


class TicketEventType(str, enum.Enum):
    CREATED = "created"
    ASSIGNED = "assigned"
    WAITING_ASSIGNMENT = "waiting_assignment"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    ARRIVAL_SCHEDULED = "arrival_scheduled"
    STARTED = "started"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REASSIGNED = "reassigned"
    CLASSIFICATION_UPDATED = "classification_updated"
    SLA_ESCALATED = "sla_escalated"
    COMMENT_ADDED = "comment_added"
    ATTACHMENT_ADDED = "attachment_added"
    ATTACHMENT_DELETED = "attachment_deleted"
    RATED = "rated"
    REOPENED = "reopened"
    RESCHEDULE_REQUESTED = "reschedule_requested"


class TicketHistory(Base):
    """Append-only status/event history for a ticket. Rows are never updated."""

    __tablename__ = "ticket_history"

    id = Column(Integer, primary_key=True, index=True)

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        nullable=False,
        index=True,
    )

    actor_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True,
    )

    event_type = Column(
        Enum(TicketEventType, native_enum=False),
        nullable=False,
    )

    from_status = Column(
        Enum(TicketStatus, native_enum=False),
        nullable=True,
    )

    to_status = Column(
        Enum(TicketStatus, native_enum=False),
        nullable=True,
    )

    details = Column(Text, nullable=True)

    # Internal entries (e.g. an internal note was added) are hidden
    # from the customer history view entirely, so neither the content
    # nor the existence of internal notes leaks to the customer.
    is_internal = Column(Boolean, nullable=False, default=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    ticket = relationship("Ticket", back_populates="history")
    actor = relationship("User", back_populates="ticket_history_events")
