
import enum

from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    TECHNICIAN = "technician"
    CUSTOMER = "customer"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    username = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    full_name = Column(String(150), nullable=False)

    hashed_password = Column(String(255), nullable=False)

    role = Column(
        Enum(UserRole, native_enum=False),
        nullable=False,
        default=UserRole.CUSTOMER,
    )

    is_active = Column(Boolean, default=True, nullable=False)

    # Residence data entered by the admin when creating a customer
    # account; ticket creation reads it from here, never from the
    # customer's request. Null for admins/technicians and legacy rows.
    building_number = Column(String(50), nullable=True)
    apartment_number = Column(String(50), nullable=True)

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

    created_tickets = relationship(
        "Ticket",
        foreign_keys="Ticket.customer_id",
        back_populates="customer",
    )

    ticket_assignments = relationship(
    "TicketAssignment",
    back_populates="technician",
)

    assigned_tickets = relationship(
        "Ticket",
        foreign_keys="Ticket.technician_id",
        back_populates="technician",
    )

    notifications = relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    ticket_history_events = relationship(
        "TicketHistory",
        back_populates="actor",
    )
