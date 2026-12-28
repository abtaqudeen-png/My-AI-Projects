import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class NotificationType(str, enum.Enum):
    TICKET_CREATED = "ticket_created"
    TICKET_ASSIGNED = "ticket_assigned"
    TICKET_WAITING = "ticket_waiting"
    TICKET_ACCEPTED = "ticket_accepted"
    TICKET_REJECTED = "ticket_rejected"
    TICKET_WITHDRAWN = "ticket_withdrawn"
    ARRIVAL_SCHEDULED = "arrival_scheduled"
    TICKET_STARTED = "ticket_started"
    TICKET_COMPLETED = "ticket_completed"
    TICKET_CANCELLED = "ticket_cancelled"
    TICKET_REASSIGNED = "ticket_reassigned"
    EMERGENCY_ESCALATED = "emergency_escalated"
    SLA_ESCALATED = "sla_escalated"
    CLASSIFICATION_UPDATED = "classification_updated"
    TICKET_COMMENT = "ticket_comment"
    TICKET_ATTACHMENT = "ticket_attachment"
    TICKET_RATED = "ticket_rated"
    TICKET_REOPENED = "ticket_reopened"
    # Customer smoothness: preventive-visit notices to the customer
    # (notify_preventive), reschedule requests and human-handoff
    # requests to admins/technician (operational, never suppressed).
    PREVENTIVE_VISIT = "preventive_visit"
    RESCHEDULE_REQUEST = "reschedule_request"
    HUMAN_HANDOFF = "human_handoff"


class Notification(Base):
    """A persisted in-app notification for a single user."""

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        nullable=True,
        index=True,
    )

    type = Column(
        Enum(NotificationType, native_enum=False),
        nullable=False,
    )

    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)

    is_read = Column(Boolean, default=False, nullable=False, index=True)
    read_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user = relationship("User", back_populates="notifications")
    ticket = relationship("Ticket", back_populates="notifications")
