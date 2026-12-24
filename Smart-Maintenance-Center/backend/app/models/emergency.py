import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class EmergencyStatus(str, enum.Enum):
    ESCALATED = "escalated"
    LINKED_TO_TICKET = "linked_to_ticket"
    RESOLVED = "resolved"


class EmergencyEvent(Base):
    """A critical safety case escalated immediately on detection.

    Recorded before (and independently of) any customer confirmation of
    an ordinary ticket, so safety escalation never waits for the review
    step. ``ticket_id`` is linked later only if the customer confirms
    creating the ticket.
    """

    __tablename__ = "emergency_events"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=True, index=True
    )
    description = Column(Text, nullable=False)
    maintenance_type = Column(String(50), nullable=False)
    safety_category = Column(String(50), nullable=True)
    building_number = Column(String(50), nullable=True)
    apartment_number = Column(String(50), nullable=True)
    fault_location = Column(String(100), nullable=True)
    status = Column(
        Enum(EmergencyStatus, native_enum=False),
        nullable=False,
        default=EmergencyStatus.ESCALATED,
    )
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    customer = relationship("User", foreign_keys="EmergencyEvent.customer_id")
    ticket = relationship("Ticket", foreign_keys="EmergencyEvent.ticket_id")
