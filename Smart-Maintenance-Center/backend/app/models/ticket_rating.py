from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class TicketRating(Base):
    """Customer rating of one completion of a ticket (1-5 stars).

    One row per completion: ``completion_number`` matches the
    ticket's completion counter at rating time, so after a reopen and
    a second completion the customer rates again into a new row while
    the earlier rating is preserved and flagged ``is_pre_reopen``.
    The current completion's rating stays editable by the customer
    until the ticket is reopened. A rating never changes severity,
    priority, or SLA retroactively.
    """

    __tablename__ = "ticket_ratings"
    __table_args__ = (
        UniqueConstraint(
            "ticket_id",
            "completion_number",
            name="uq_ticket_ratings_ticket_completion",
        ),
        CheckConstraint(
            "stars >= 1 AND stars <= 5", name="ck_ticket_ratings_stars"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=False, index=True
    )
    customer_id = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    # Technician who completed the ticket being rated (for stats);
    # null when an admin completed/closed it without a technician.
    technician_id = Column(
        Integer, ForeignKey("users.id"), nullable=True, index=True
    )
    completion_number = Column(Integer, nullable=False, default=1)
    stars = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    is_pre_reopen = Column(Boolean, nullable=False, default=False)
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

    ticket = relationship("Ticket", back_populates="ratings")
    customer = relationship(
        "User", foreign_keys="TicketRating.customer_id"
    )
    technician = relationship(
        "User", foreign_keys="TicketRating.technician_id"
    )
