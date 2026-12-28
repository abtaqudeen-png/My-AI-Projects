import enum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class CommentVisibility(str, enum.Enum):
    # Visible to every party who can see the ticket (customer owner,
    # currently assigned technician, admins).
    SHARED = "shared"
    # Admin/technician only; never shown to the customer in any list,
    # history entry, or notification.
    INTERNAL = "internal"


class TicketComment(Base):
    """One message in a ticket thread. Comments are append-only:
    there is deliberately no edit or delete path."""

    __tablename__ = "ticket_comments"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(
        Integer, ForeignKey("tickets.id"), nullable=False, index=True
    )
    author_id = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )
    visibility = Column(
        Enum(CommentVisibility, native_enum=False),
        nullable=False,
        default=CommentVisibility.SHARED,
    )
    body = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    ticket = relationship("Ticket", back_populates="comments")
    author = relationship("User", foreign_keys="TicketComment.author_id")
