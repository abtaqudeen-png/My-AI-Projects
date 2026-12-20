
import enum

from sqlalchemy import (
    Column,
    Index,
    text,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AssignmentStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TicketAssignment(Base):
    """One assignment attempt. A new row is created per attempt; rows are
    closed (rejected/withdrawn/completed/cancelled), never deleted or reused.
    """

    __tablename__ = "ticket_assignments"

    __table_args__ = (
        # At most one active (pending/accepted) assignment per ticket,
        # enforced by the database itself as a concurrency backstop.
        Index(
            "uq_ticket_assignments_one_active",
            "ticket_id",
            unique=True,
            sqlite_where=text("status IN ('PENDING', 'ACCEPTED')"),
            postgresql_where=text("status IN ('PENDING', 'ACCEPTED')"),
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        nullable=False,
        index=True,
    )

    technician_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    status = Column(
        Enum(AssignmentStatus, native_enum=False),
        nullable=False,
        default=AssignmentStatus.PENDING,
    )

    response_reason = Column(Text, nullable=True)

    assigned_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    responded_at = Column(DateTime(timezone=True), nullable=True)

    closed_at = Column(DateTime(timezone=True), nullable=True)

    ticket = relationship(
        "Ticket",
        back_populates="assignments",
    )

    technician = relationship(
        "User",
        back_populates="ticket_assignments",
    )
