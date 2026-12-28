"""Human-handoff requests (طلب تحدث مع موظف).

A customer asking to talk to a staff member creates one of these rows
plus admin notifications and an audit entry. This is deliberately not
a live chat: staff follow up through the customer's ticket /
notifications. Rows also back the 10-minute dedupe window.
"""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class HumanHandoffRequest(Base):
    __tablename__ = "human_handoff_requests"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=True, index=True
    )
    message = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default="open")
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    customer = relationship("User", foreign_keys="HumanHandoffRequest.customer_id")
    ticket = relationship("Ticket", foreign_keys="HumanHandoffRequest.ticket_id")
